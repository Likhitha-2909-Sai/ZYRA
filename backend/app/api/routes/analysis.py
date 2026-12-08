from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import SessionLocal, get_db
from app.models.models import Analysis, Event, Feedback, Phase, ThemeDetail, Upload, User
from app.schemas.schemas import RunAnalysisRequest, ThemeMergeRequest, ThemeRenameRequest
from app.services.analysis_orchestrator import run_full_analysis
from app.services.llm_client import LLMClient, LLMNotConfiguredError, LLMRequestError

router = APIRouter(prefix="/analysis", tags=["Analysis"])


def _ensure_owned_upload(db: Session, user_id: str, upload_id: str) -> Upload:
    up = db.query(Upload).filter(Upload.upload_id == upload_id, Upload.user_id == user_id).first()
    if not up:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload not found.")
    return up


def _ensure_owned_analysis(db: Session, user_id: str, analysis_id: str) -> Analysis:
    a = db.query(Analysis).filter(Analysis.analysis_id == analysis_id, Analysis.user_id == user_id).first()
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return a


def _norm_str_list(val: Any) -> List[str]:
    if isinstance(val, list):
        return [str(x) for x in val if x is not None and str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def _normalize_recs(raw: Any) -> List[Dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in raw:
        if isinstance(item, dict):
            out.append({
                "title": str(item.get("title") or "Recommendation"),
                "explanation": str(item.get("explanation") or ""),
                "related_theme": str(item.get("related_theme") or "General"),
                "supporting_feedback": _norm_str_list(item.get("supporting_feedback")),
                "frequency_of_concern": int(item.get("frequency_of_concern", 0) or 0),
                "priority": str(item.get("priority") or "medium").lower(),
                "suggested_action": str(item.get("suggested_action") or ""),
            })
        elif isinstance(item, str) and item.strip():
            out.append({
                "title": item.strip()[:80],
                "explanation": item.strip(),
                "related_theme": "General",
                "supporting_feedback": [],
                "frequency_of_concern": 1,
                "priority": "medium",
                "suggested_action": item.strip(),
            })
    return out


def _analysis_to_dict(a: Analysis, db: Session) -> Dict[str, Any]:
    up = db.query(Upload).filter(Upload.upload_id == a.upload_id).first()
    ev = db.query(Event).filter(Event.event_id == up.event_id).first() if up else None
    ph = db.query(Phase).filter(Phase.phase_id == up.phase_id).first() if up and up.phase_id else None
    return {
        "analysis_id": a.analysis_id,
        "upload_id": a.upload_id,
        "event_id": ev.event_id if ev else None,
        "event_title": ev.title if ev else "Workshop",
        "phase_id": ph.phase_id if ph else None,
        "phase_name": ph.phase_name if ph else None,
        "filename": up.filename if up else "",
        "upload_date": up.upload_date.isoformat() if up else None,
        "overall_summary": a.overall_summary,
        "sentiment_results": a.sentiment_results,
        "theme_results": a.theme_results,
        "aspect_results": a.aspect_results,
        "complaint_results": a.complaint_results,
        "highlight_results": a.highlight_results,
        "suggestion_results": a.suggestion_results,
        "keyword_results": a.keyword_results,
        "temporal_results": a.temporal_results,
        "recommendations": _normalize_recs(a.recommendations),
        "language_distribution": a.language_distribution,
        "target_language": a.target_language,
        "llm_provider": a.llm_provider,
        "llm_model": a.llm_model,
        "analysis_limitations": a.analysis_limitations,
        "status": a.status,
        "created_at": a.created_at.isoformat(),
    }


def _bg_run_analysis(upload_id: str, user_id: str, target_language: str, num_themes: Optional[int]) -> None:
    db = SessionLocal()
    try:
        upload = db.query(Upload).filter(Upload.upload_id == upload_id, Upload.user_id == user_id).first()
        if upload:
            run_full_analysis(
                db=db,
                upload=upload,
                user_id=user_id,
                target_language=target_language,
                num_themes=num_themes,
            )
    finally:
        db.close()


@router.post("/{upload_id}/run")
def run_analysis(
    upload_id: str,
    payload: RunAnalysisRequest = RunAnalysisRequest(),
    background_tasks: BackgroundTasks = None,
    async_mode: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    upload = _ensure_owned_upload(db, current_user.user_id, upload_id)
    if upload.processing_status == "uploaded":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please confirm the column mapping before running AI analysis.",
        )

    llm = LLMClient()
    try:
        llm.ensure_configured()
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "LLM_NOT_CONFIGURED", "message": str(exc)},
        )

    if async_mode and background_tasks is not None:
        upload.processing_status = "processing"
        db.commit()
        background_tasks.add_task(
            _bg_run_analysis,
            upload.upload_id,
            current_user.user_id,
            payload.target_language,
            payload.num_themes,
        )
        return {"status": "processing", "upload_id": upload.upload_id}

    try:
        analysis = run_full_analysis(
            db=db,
            upload=upload,
            user_id=current_user.user_id,
            target_language=payload.target_language,
            num_themes=payload.num_themes,
            llm_client=llm,
        )
        return _analysis_to_dict(analysis, db)
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "LLM_NOT_CONFIGURED", "message": str(exc)},
        )
    except LLMRequestError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("")
def list_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analyses = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.user_id)
        .order_by(Analysis.created_at.desc())
        .all()
    )
    return [_analysis_to_dict(a, db) for a in analyses]


@router.get("/{analysis_id}")
def get_analysis(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = _ensure_owned_analysis(db, current_user.user_id, analysis_id)
    return _analysis_to_dict(a, db)


@router.get("/{analysis_id}/dashboard")
def get_analysis_dashboard(
    analysis_id: str,
    language: Optional[str] = Query(default=None),
    theme: Optional[str] = Query(default=None),
    sentiment: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = _ensure_owned_analysis(db, current_user.user_id, analysis_id)
    data = _analysis_to_dict(a, db)

    q = db.query(Feedback).filter(Feedback.upload_id == a.upload_id, Feedback.is_valid.is_(True))
    if language:
        q = q.filter(Feedback.language == language)
    if theme:
        q = q.filter(Feedback.assigned_theme == theme)
    if sentiment:
        q = q.filter(Feedback.overall_sentiment == sentiment)

    rows = q.order_by(Feedback.created_at.asc()).all()
    data["filtered_feedback_count"] = len(rows)
    data["feedback_samples"] = [
        {
            "feedback_id": r.feedback_id,
            "question": r.question,
            "original_response": r.original_response,
            "translated_response": r.translated_response,
            "language": r.language,
            "overall_sentiment": r.overall_sentiment,
            "sentiment_confidence": r.sentiment_confidence,
            "aspect_sentiments": r.aspect_sentiments or [],
            "assigned_theme": r.assigned_theme,
            "participant_name": r.participant_name,
        }
        for r in rows[:2000]
    ]
    return data


@router.post("/{analysis_id}/themes/rename")
def rename_theme(
    analysis_id: str,
    payload: ThemeRenameRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = _ensure_owned_analysis(db, current_user.user_id, analysis_id)
    themes = list(a.theme_results or [])
    new_name = payload.new_name.strip()
    found = False
    for t in themes:
        if t["theme_name"] == payload.old_name:
            t["theme_name"] = new_name
            found = True
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Theme not found.")

    a.theme_results = themes
    db.query(ThemeDetail).filter(
        ThemeDetail.analysis_id == a.analysis_id, ThemeDetail.theme_name == payload.old_name
    ).update({"theme_name": new_name})
    db.query(Feedback).filter(
        Feedback.upload_id == a.upload_id, Feedback.assigned_theme == payload.old_name
    ).update({"assigned_theme": new_name})
    db.commit()
    db.refresh(a)
    return _analysis_to_dict(a, db)


@router.post("/{analysis_id}/themes/merge")
def merge_themes(
    analysis_id: str,
    payload: ThemeMergeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = _ensure_owned_analysis(db, current_user.user_id, analysis_id)
    themes = list(a.theme_results or [])
    source_set = set(payload.source_themes)
    to_merge = [t for t in themes if t["theme_name"] in source_set]
    if len(to_merge) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Select at least 2 existing themes to merge.")

    remaining = [t for t in themes if t["theme_name"] not in source_set]
    merged_freq = sum(t.get("frequency", 0) for t in to_merge)
    merged_pct = round(sum(t.get("percentage", 0.0) for t in to_merge), 1)
    merged_sent = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
    merged_reps = []
    merged_insights = []
    for t in to_merge:
        for k in merged_sent:
            merged_sent[k] += t.get("sentiment_distribution", {}).get(k, 0)
        merged_reps.extend(t.get("representative_feedback", [])[:3])
        merged_insights.extend(t.get("main_insights", [])[:2])

    merged_obj = {
        "theme_name": payload.target_name.strip(),
        "description": f"Merged theme from: {', '.join(payload.source_themes)}",
        "frequency": merged_freq,
        "percentage": merged_pct,
        "sentiment_distribution": merged_sent,
        "representative_feedback": merged_reps[:5],
        "main_insights": merged_insights[:4],
    }
    remaining.append(merged_obj)
    remaining.sort(key=lambda x: x["frequency"], reverse=True)
    a.theme_results = remaining

    db.query(Feedback).filter(
        Feedback.upload_id == a.upload_id, Feedback.assigned_theme.in_(list(source_set))
    ).update({"assigned_theme": merged_obj["theme_name"]}, synchronize_session=False)

    db.query(ThemeDetail).filter(ThemeDetail.analysis_id == a.analysis_id).delete()
    for td in remaining:
        db.add(
            ThemeDetail(
                analysis_id=a.analysis_id,
                theme_name=td["theme_name"],
                description=td.get("description", ""),
                frequency=td["frequency"],
                percentage=td["percentage"],
                sentiment_distribution=td["sentiment_distribution"],
                representative_feedback=td.get("representative_feedback", []),
                main_insights=td.get("main_insights", []),
            )
        )

    db.commit()
    db.refresh(a)
    return _analysis_to_dict(a, db)


@router.post("/{analysis_id}/recommendations/regenerate")
def regenerate_recommendations(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = _ensure_owned_analysis(db, current_user.user_id, analysis_id)
    llm = LLMClient()
    llm.ensure_configured()

    rows = (
        db.query(Feedback)
        .filter(Feedback.upload_id == a.upload_id, Feedback.is_valid.is_(True))
        .limit(300)
        .all()
    )
    records = [
        {
            "feedback_id": r.feedback_id,
            "question": r.question,
            "original_response": r.original_response,
            "normalized_response": r.normalized_response,
            "translated_text": r.translated_response,
            "language": r.language,
            "overall_sentiment": r.overall_sentiment,
            "assigned_theme": r.assigned_theme,
            "aspects": r.aspect_sentiments or [],
            "is_complaint": r.overall_sentiment in {"negative", "mixed"},
            "is_highlight": r.overall_sentiment == "positive",
            "is_suggestion": False,
        }
        for r in rows
    ]
    from app.services.recommendations.engine import generate_complaints_highlights_and_recommendations

    synth = generate_complaints_highlights_and_recommendations(
        records=records,
        sentiment_results=a.sentiment_results or {},
        theme_results=a.theme_results or [],
        aspect_results=a.aspect_results or [],
        llm=llm,
        target_language=a.target_language or "en",
    )
    a.overall_summary = synth["overall_summary"]
    a.complaint_results = synth["complaint_results"]
    a.highlight_results = synth["highlight_results"]
    a.suggestion_results = synth["suggestion_results"]
    a.recommendations = synth["recommendations"]
    sent_payload = dict(a.sentiment_results or {})
    sent_payload["conclusion"] = synth.get("conclusion", "")
    sent_payload["strengths"] = synth.get("strengths", [])
    sent_payload["weaknesses"] = synth.get("weaknesses", [])
    sent_payload["improvements"] = synth.get("improvements", [])
    a.sentiment_results = sent_payload
    db.commit()
    db.refresh(a)
    return _analysis_to_dict(a, db)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = _ensure_owned_analysis(db, current_user.user_id, analysis_id)
    db.delete(a)
    db.commit()
    return None
