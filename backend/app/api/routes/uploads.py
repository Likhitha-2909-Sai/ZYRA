import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.models import Analysis, Event, Feedback, Organization, Phase, Upload, User
from app.schemas.schemas import ColumnMapping, UploadOut, UploadPreviewOut
from app.services.file_processing.parser import (
    compute_file_hash,
    dataframe_preview,
    load_feedback_dataframe,
    suggest_column_mapping,
    validate_file_extension,
)
from app.services.preprocessing.pipeline import preprocess_dataframe

router = APIRouter(prefix="/uploads", tags=["Uploads"])


def _serialize_upload(upload: Upload, db: Session, is_dup_file: bool = False) -> UploadOut:
    event = db.query(Event).filter(Event.event_id == upload.event_id).first()
    phase = db.query(Phase).filter(Phase.phase_id == upload.phase_id).first() if upload.phase_id else None
    latest_analysis = (
        db.query(Analysis)
        .filter(Analysis.upload_id == upload.upload_id)
        .order_by(Analysis.created_at.desc())
        .first()
    )
    return UploadOut(
        upload_id=upload.upload_id,
        user_id=upload.user_id,
        event_id=upload.event_id,
        phase_id=upload.phase_id,
        filename=upload.filename,
        file_type=upload.file_type,
        file_size_bytes=upload.file_size_bytes,
        file_hash=upload.file_hash,
        processing_status=upload.processing_status,
        progress_message=upload.progress_message,
        error_message=upload.error_message,
        detected_columns=upload.detected_columns,
        column_mapping=upload.column_mapping,
        row_count=upload.row_count,
        valid_count=upload.valid_count,
        invalid_count=upload.invalid_count,
        duplicate_count=upload.duplicate_count,
        upload_date=upload.upload_date,
        is_duplicate_file=is_dup_file,
        event_title=event.title if event else None,
        phase_name=phase.phase_name if phase else None,
        latest_analysis_id=latest_analysis.analysis_id if latest_analysis else None,
    )


def _ensure_owned_upload(db: Session, user_id: str, upload_id: str) -> Upload:
    up = db.query(Upload).filter(Upload.upload_id == upload_id, Upload.user_id == user_id).first()
    if not up:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload not found.")
    return up


@router.post("", response_model=List[UploadPreviewOut], status_code=status.HTTP_201_CREATED)
async def upload_feedback_files(
    files: List[UploadFile] = File(...),
    event_id: Optional[str] = Form(default=None),
    phase_id: Optional[str] = Form(default=None),
    new_event_title: Optional[str] = Form(default=None),
    new_event_type: Optional[str] = Form(default="Workshop"),
    new_phase_name: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file provided.")
    if len(files) != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Single feedback upload accepts only ONE file at a time. Use Comparison Reports to upload multiple files.",
        )

    org = db.query(Organization).filter(Organization.owner_id == current_user.user_id).first()
    if not org:
        org = Organization(name=f"{current_user.display_name or current_user.email}'s Workspace", owner_id=current_user.user_id)
        db.add(org)
        db.flush()

    target_event: Optional[Event] = None
    if new_event_title and new_event_title.strip():
        target_event = Event(
            organization_id=org.organization_id,
            title=new_event_title.strip(),
            event_type=(new_event_type or "Workshop").strip(),
        )
        db.add(target_event)
        db.flush()
    elif event_id:
        target_event = (
            db.query(Event)
            .filter(Event.event_id == event_id, Event.organization_id == org.organization_id)
            .first()
        )
        if not target_event:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected event not found.")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select an existing event or provide a new event title.",
        )

    target_phase_id: Optional[str] = None
    if new_phase_name and new_phase_name.strip():
        existing_count = db.query(Phase).filter(Phase.event_id == target_event.event_id).count()
        ph = Phase(
            event_id=target_event.event_id,
            phase_name=new_phase_name.strip(),
            phase_order=existing_count + 1,
        )
        db.add(ph)
        db.flush()
        target_phase_id = ph.phase_id
    elif phase_id:
        ph = db.query(Phase).filter(Phase.phase_id == phase_id, Phase.event_id == target_event.event_id).first()
        if not ph:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected phase not found for this event.")
        target_phase_id = ph.phase_id

    user_upload_dir = settings.resolved_upload_dir / current_user.user_id
    user_upload_dir.mkdir(parents=True, exist_ok=True)

    previews: List[UploadPreviewOut] = []
    for file in files:
        safe_name = Path(file.filename or "upload.csv").name
        try:
            file_type = validate_file_extension(safe_name)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

        import hashlib
        stored_filename = f"{uuid.uuid4().hex}_{safe_name}"
        stored_path = user_upload_dir / stored_filename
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
                        detail=f"File '{safe_name}' exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
                    )
                hasher.update(chunk)
                out_f.write(chunk)

        if total_bytes == 0:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"File '{safe_name}' is empty.")

        file_hash = hasher.hexdigest()
        dup_existing = (
            db.query(Upload)
            .filter(Upload.user_id == current_user.user_id, Upload.file_hash == file_hash)
            .first()
        )

        try:
            df = load_feedback_dataframe(stored_path, file_type)
        except Exception as exc:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not parse '{safe_name}': {exc}",
            )

        if df.empty or len(df.columns) == 0:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{safe_name}' contains no readable rows or columns.",
            )

        suggested, ambiguous = suggest_column_mapping(df)
        columns = list(df.columns)
        rows_preview = dataframe_preview(df, limit=12)

        upload = Upload(
            user_id=current_user.user_id,
            event_id=target_event.event_id,
            phase_id=target_phase_id,
            filename=safe_name,
            stored_path=str(stored_path),
            file_hash=file_hash,
            file_type=file_type,
            file_size_bytes=total_bytes,
            detected_columns=columns,
            column_mapping=suggested,
            processing_status="uploaded",
            row_count=len(df),
        )
        db.add(upload)
        db.commit()
        db.refresh(upload)

        previews.append(
            UploadPreviewOut(
                upload=_serialize_upload(upload, db, is_dup_file=dup_existing is not None),
                columns=columns,
                suggested_mapping=suggested,
                mapping_ambiguous=ambiguous,
                preview_rows=rows_preview,
                total_rows=len(df),
            )
        )

    return previews


@router.post("/{upload_id}/confirm", response_model=UploadOut)
def confirm_upload_mapping(
    upload_id: str,
    mapping: ColumnMapping,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    upload = _ensure_owned_upload(db, current_user.user_id, upload_id)
    file_path = Path(upload.stored_path)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored upload file is missing.")

    df = load_feedback_dataframe(file_path, upload.file_type)
    mapping_dict = mapping.model_dump()

    try:
        records, stats = preprocess_dataframe(df, mapping_dict)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    # Clear previous feedback if re-confirming
    db.query(Feedback).filter(Feedback.upload_id == upload.upload_id).delete()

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
    del records, df
    for i in range(0, len(mappings), 2500):
        db.bulk_insert_mappings(Feedback, mappings[i : i + 2500])
    del mappings

    upload.column_mapping = mapping_dict
    upload.row_count = stats["row_count"]
    upload.valid_count = stats["valid_count"]
    upload.invalid_count = stats["invalid_count"]
    upload.duplicate_count = stats["duplicate_count"]
    upload.processing_status = "confirmed"
    upload.error_message = None

    db.commit()
    db.refresh(upload)
    return _serialize_upload(upload, db)


@router.get("", response_model=List[UploadOut])
def list_uploads(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uploads = (
        db.query(Upload)
        .filter(Upload.user_id == current_user.user_id)
        .order_by(Upload.upload_date.desc())
        .all()
    )
    return [_serialize_upload(u, db) for u in uploads]


@router.get("/{upload_id}", response_model=UploadPreviewOut)
def get_upload_detail(
    upload_id: str,
    include_preview: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    upload = _ensure_owned_upload(db, current_user.user_id, upload_id)
    file_path = Path(upload.stored_path)
    preview_rows = []
    columns = upload.detected_columns or []
    if include_preview and upload.processing_status == "uploaded" and file_path.exists():
        df = load_feedback_dataframe(file_path, upload.file_type, preview_limit=12)
        columns = list(df.columns)
        preview_rows = dataframe_preview(df, limit=12)
    return UploadPreviewOut(
        upload=_serialize_upload(upload, db),
        columns=columns,
        suggested_mapping=upload.column_mapping or {},
        mapping_ambiguous=False,
        preview_rows=preview_rows,
        total_rows=upload.row_count,
    )


@router.delete("/{upload_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_upload(
    upload_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    upload = _ensure_owned_upload(db, current_user.user_id, upload_id)
    Path(upload.stored_path).unlink(missing_ok=True)
    db.delete(upload)
    db.commit()
    return None
