import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.database.session import SessionLocal, get_db
from app.models.models import Analysis, Comparison, Event, Feedback, Organization, Phase, Upload, User
from app.schemas.schemas import ComparisonCreateRequest
from app.services.analysis_orchestrator import run_full_analysis
from app.services.comparison.engine import build_comparison_data
from app.services.file_processing.parser import (
    compute_file_hash,
    load_feedback_dataframe,
    suggest_column_mapping,
    validate_file_extension,
)
from app.services.llm_client import LLMClient, LLMNotConfiguredError, LLMRequestError
from app.services.preprocessing.pipeline import preprocess_dataframe

router = APIRouter(prefix="/comparisons", tags=["Comparisons"])

_CMP_JOBS: Dict[str, Dict[str, Any]] = {}
_CMP_JOBS_LOCK = threading.Lock()


def _set_cmp_job(job_id: str, **updates: Any) -> None:
    with _CMP_JOBS_LOCK:
        if job_id in _CMP_JOBS:
            _CMP_JOBS[job_id].update(updates)


def _bg_run_comparison_job(
    job_id: str,
    user_id: str,
    title: str,
    comparison_type: str,
    clean_motive: str,
    target_language: str,
    upload_items: List[Dict[str, Any]],
) -> None:
    db = SessionLocal()
    try:
        llm = LLMClient()
        llm.ensure_configured()
        meta_list: List[Dict[str, Any]] = []
        event_ids: List[str] = []
        analysis_ids: List[str] = []
        total_files = len(upload_items)

        for idx, item in enumerate(upload_items):
            up = db.query(Upload).filter(Upload.upload_id == item["upload_id"]).first()
            if not up:
                raise ValueError("Uploaded comparison dataset missing.")
            _set_cmp_job(
                job_id,
                progress_message=f"Analyzing dataset {idx + 1} / {total_files}: {up.filename}...",
            )
            analysis_obj = run_full_analysis(
                db=db,
                upload=up,
                user_id=user_id,
                target_language=target_language,
                llm_client=llm,
            )
            event_ids.append(item["event_id"])
            analysis_ids.append(analysis_obj.analysis_id)
            meta_list.append(
                {
                    "analysis": analysis_obj,
                    "event_id": item["event_id"],
                    "label": item["label"],
                }
            )

        _set_cmp_job(
            job_id,
            progress_message="Aligning cross-cohort themes, aspects & building motive-driven report...",
        )
        results = build_comparison_data(
            meta_list,
            llm=llm,
            comparison_type=comparison_type,
            motive=clean_motive,
        )
        comp = Comparison(
            user_id=user_id,
            title=title,
            comparison_type=comparison_type,
            motive=clean_motive,
            event_ids=event_ids,
            analysis_ids=analysis_ids,
            comparison_results=results,
        )
        db.add(comp)
        db.commit()
        db.refresh(comp)
        _set_cmp_job(
            job_id,
            status="completed",
            progress_message="Comparison complete!",
            comparison=_serialize_comparison(comp),
        )
    except Exception as exc:
        _set_cmp_job(job_id, status="failed", error=str(exc)[:500])
    finally:
        db.close()


def _serialize_comparison(c: Comparison) -> Dict[str, Any]:
    return {
        "comparison_id": c.comparison_id,
        "title": c.title,
        "comparison_type": c.comparison_type,
        "motive": c.motive or (c.comparison_results or {}).get("motive", ""),
        "event_ids": c.event_ids,
        "analysis_ids": c.analysis_ids,
        "comparison_results": c.comparison_results,
        "created_at": c.created_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_comparison(
    payload: ComparisonCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    motive = payload.motive.strip()
    if len(motive) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Comparison motive ('What is the purpose of this comparison?') is required.",
        )

    analyses = (
        db.query(Analysis)
        .filter(Analysis.analysis_id.in_(payload.analysis_ids), Analysis.user_id == current_user.user_id)
        .all()
    )
    if len(analyses) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select at least 2 completed analyses that belong to your account.",
        )

    by_id = {a.analysis_id: a for a in analyses}
    ordered = [by_id[aid] for aid in payload.analysis_ids if aid in by_id]

    meta_list: List[Dict[str, Any]] = []
    event_ids: List[str] = []
    for a in ordered:
        up = db.query(Upload).filter(Upload.upload_id == a.upload_id).first()
        ev = db.query(Event).filter(Event.event_id == up.event_id).first() if up else None
        ph = db.query(Phase).filter(Phase.phase_id == up.phase_id).first() if up and up.phase_id else None
        label = ev.title if ev else "Event"
        if ph:
            label = f"{label} — {ph.phase_name}"
        if ev:
            event_ids.append(ev.event_id)
        meta_list.append({"analysis": a, "event_id": ev.event_id if ev else "", "label": label})

    llm = LLMClient()
    try:
        results = build_comparison_data(
            meta_list,
            llm=llm,
            comparison_type=payload.comparison_type,
            motive=motive,
        )
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "LLM_NOT_CONFIGURED", "message": str(exc)},
        )
    except LLMRequestError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    comp = Comparison(
        user_id=current_user.user_id,
        title=payload.title.strip(),
        comparison_type=payload.comparison_type,
        motive=motive,
        event_ids=event_ids,
        analysis_ids=[a.analysis_id for a in ordered],
        comparison_results=results,
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return _serialize_comparison(comp)


@router.post("/upload-and-compare", status_code=status.HTTP_201_CREATED)
async def upload_multiple_and_compare(
    files: List[UploadFile] = File(...),
    title: str = Form(...),
    comparison_type: str = Form(default="events"),
    motive: str = Form(...),
    target_language: str = Form(default="en"),
    async_mode: bool = Query(default=False),
    background_tasks: BackgroundTasks = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    clean_motive = (motive or "").strip()
    if len(clean_motive) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter the purpose/motive of this comparison before starting.",
        )
    if not files or len(files) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Comparison Reports require uploading at least TWO feedback files.",
        )

    llm = LLMClient(settings)
    try:
        llm.ensure_configured()
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "LLM_NOT_CONFIGURED", "message": str(exc)},
        )

    org = db.query(Organization).filter(Organization.owner_id == current_user.user_id).first()
    if not org:
        org = Organization(name=f"{current_user.display_name or current_user.email}'s Workspace", owner_id=current_user.user_id)
        db.add(org)
        db.flush()

    user_upload_dir = settings.resolved_upload_dir / current_user.user_id
    user_upload_dir.mkdir(parents=True, exist_ok=True)

    meta_list: List[Dict[str, Any]] = []
    event_ids: List[str] = []
    analysis_ids: List[str] = []
    prepared_items: List[Dict[str, Any]] = []

    base_event = None
    if comparison_type == "phases":
        base_event = Event(
            organization_id=org.organization_id,
            title=title.strip() or "Multi-Phase Comparison Event",
            event_type="Workshop",
        )
        db.add(base_event)
        db.flush()

    for idx, file in enumerate(files):
        safe_name = Path(file.filename or f"dataset_{idx+1}.csv").name
        try:
            file_type = validate_file_extension(safe_name)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

        import hashlib
        stored_path = user_upload_dir / f"{uuid.uuid4().hex}_{safe_name}"
        hasher = hashlib.sha256()
        total_bytes = 0
        with stored_path.open("wb") as out_f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if settings.max_upload_bytes > 0 and total_bytes > settings.max_upload_bytes:
                    out_f.close()
                    stored_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File '{safe_name}' exceeds {settings.MAX_UPLOAD_SIZE_MB} MB.",
                    )
                hasher.update(chunk)
                out_f.write(chunk)

        if total_bytes == 0:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"File '{safe_name}' is empty.")

        try:
            df = load_feedback_dataframe(stored_path, file_type)
        except Exception as exc:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Could not parse '{safe_name}': {exc}")

        if df.empty or len(df.columns) == 0:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"File '{safe_name}' has no readable rows.")

        suggested_map, _ = suggest_column_mapping(df)
        records, stats = preprocess_dataframe(df, suggested_map)

        stem_label = Path(safe_name).stem.replace("_", " ").strip()
        if comparison_type == "phases" and base_event is not None:
            ev = base_event
            ph = Phase(event_id=ev.event_id, phase_name=stem_label or f"Phase {idx+1}", phase_order=idx + 1)
            db.add(ph)
            db.flush()
            phase_id = ph.phase_id
            label = f"{ev.title} — {ph.phase_name}"
        else:
            ev = Event(
                organization_id=org.organization_id,
                title=stem_label or f"Dataset {idx+1}",
                event_type="Workshop",
            )
            db.add(ev)
            db.flush()
            phase_id = None
            label = ev.title

        upload = Upload(
            user_id=current_user.user_id,
            event_id=ev.event_id,
            phase_id=phase_id,
            filename=safe_name,
            stored_path=str(stored_path),
            file_hash=hasher.hexdigest(),
            file_type=file_type,
            file_size_bytes=total_bytes,
            detected_columns=list(df.columns),
            column_mapping=suggested_map,
            processing_status="confirmed",
            row_count=stats["row_count"],
            valid_count=stats["valid_count"],
            invalid_count=stats["invalid_count"],
            duplicate_count=stats["duplicate_count"],
        )
        db.add(upload)
        db.flush()

        mappings = [
            {
                "feedback_id": str(uuid.uuid4()),
                "upload_id": upload.upload_id,
                "question": rec.question,
                "original_response": rec.original_response,
                "normalized_response": rec.normalized_response,
                "participant_id": rec.participant_id,
                "participant_name": rec.participant_name,
                "participant_email": rec.participant_email,
                "language": rec.language,
                "is_duplicate": rec.is_duplicate,
                "is_valid": rec.is_valid,
                "response_date": rec.response_date,
            }
            for rec in records
        ]
        for i in range(0, len(mappings), 5000):
            db.bulk_insert_mappings(Feedback, mappings[i : i + 5000])
        db.commit()
        db.refresh(upload)
        prepared_items.append({"upload": upload, "upload_id": upload.upload_id, "event_id": ev.event_id, "label": label})

    if async_mode and background_tasks is not None:
        job_id = str(uuid.uuid4())
        with _CMP_JOBS_LOCK:
            _CMP_JOBS[job_id] = {
                "job_id": job_id,
                "user_id": current_user.user_id,
                "status": "processing",
                "progress_message": f"Queued {len(prepared_items)} datasets — analyzing dataset 1 / {len(prepared_items)}...",
                "comparison": None,
                "error": None,
            }
        background_tasks.add_task(
            _bg_run_comparison_job,
            job_id,
            current_user.user_id,
            title.strip(),
            comparison_type,
            clean_motive,
            target_language,
            [{"upload_id": p["upload_id"], "event_id": p["event_id"], "label": p["label"]} for p in prepared_items],
        )
        return {
            "status": "processing",
            "job_id": job_id,
            "progress_message": f"Queued {len(prepared_items)} datasets — starting comparison pipeline...",
        }

    for p in prepared_items:
        upload = p["upload"]
        ev_id = p["event_id"]
        label = p["label"]
        try:
            analysis_obj = run_full_analysis(
                db=db,
                upload=upload,
                user_id=current_user.user_id,
                target_language=target_language,
                llm_client=llm,
            )
        except LLMRequestError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

        event_ids.append(ev_id)
        analysis_ids.append(analysis_obj.analysis_id)
        meta_list.append({"analysis": analysis_obj, "event_id": ev_id, "label": label})

    try:
        results = build_comparison_data(
            meta_list,
            llm=llm,
            comparison_type=comparison_type,
            motive=clean_motive,
        )
    except LLMRequestError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    comp = Comparison(
        user_id=current_user.user_id,
        title=title.strip(),
        comparison_type=comparison_type,
        motive=clean_motive,
        event_ids=event_ids,
        analysis_ids=analysis_ids,
        comparison_results=results,
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return _serialize_comparison(comp)


@router.get("/jobs/{job_id}")
def get_comparison_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
):
    with _CMP_JOBS_LOCK:
        job = _CMP_JOBS.get(job_id)
        if not job or job["user_id"] != current_user.user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comparison job not found.")
        return {
            "job_id": job["job_id"],
            "status": job["status"],
            "progress_message": job["progress_message"],
            "comparison": job["comparison"],
            "error": job["error"],
        }


@router.get("")
def list_comparisons(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Comparison)
        .filter(Comparison.user_id == current_user.user_id)
        .order_by(Comparison.created_at.desc())
        .all()
    )
    return [_serialize_comparison(c) for c in rows]


@router.get("/{comparison_id}")
def get_comparison(
    comparison_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = (
        db.query(Comparison)
        .filter(Comparison.comparison_id == comparison_id, Comparison.user_id == current_user.user_id)
        .first()
    )
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found.")
    return _serialize_comparison(c)


@router.delete("/{comparison_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comparison(
    comparison_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = (
        db.query(Comparison)
        .filter(Comparison.comparison_id == comparison_id, Comparison.user_id == current_user.user_id)
        .first()
    )
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found.")
    db.delete(c)
    db.commit()
    return None
