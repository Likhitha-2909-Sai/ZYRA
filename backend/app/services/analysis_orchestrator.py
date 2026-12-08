import gc
import logging
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import Analysis, Feedback, ThemeDetail, Upload
from app.services.llm_client import LLMClient
from app.services.recommendations.engine import generate_complaints_highlights_and_recommendations
from app.services.sentiment.analyzer import aggregate_sentiment_and_aspects, analyze_sentiment_batch
from app.services.themes.extractor import extract_keywords_and_phrases, extract_themes

logger = logging.getLogger(__name__)


def _compute_temporal_results(feedback_rows: List[Feedback]) -> Dict[str, Any]:
    """Computes genuine temporal trends ONLY when response_date exists in the uploaded dataset."""
    dated = [f for f in feedback_rows if f.response_date is not None and f.is_valid]
    if len(dated) < 2:
        return {"has_temporal_data": False, "timeline": [], "theme_timeline": []}

    by_day: Dict[str, List[Feedback]] = defaultdict(list)
    for f in dated:
        day_key = f.response_date.strftime("%Y-%m-%d")
        by_day[day_key].append(f)

    timeline = []
    theme_timeline = []
    for day in sorted(by_day.keys()):
        items = by_day[day]
        total = len(items)
        pos = sum(1 for i in items if i.overall_sentiment == "positive")
        neg = sum(1 for i in items if i.overall_sentiment == "negative")
        neu = sum(1 for i in items if i.overall_sentiment == "neutral")
        mix = sum(1 for i in items if i.overall_sentiment == "mixed")
        timeline.append(
            {
                "date": day,
                "total": total,
                "positive": pos,
                "negative": neg,
                "neutral": neu,
                "mixed": mix,
                "positive_pct": round((pos / total) * 100, 1),
                "negative_pct": round((neg / total) * 100, 1),
            }
        )
        theme_counts = Counter(i.assigned_theme or "Other" for i in items)
        row: Dict[str, Any] = {"date": day}
        for tname, cnt in theme_counts.items():
            row[tname] = cnt
        theme_timeline.append(row)

    return {"has_temporal_data": True, "timeline": timeline, "theme_timeline": theme_timeline}


def run_full_analysis(
    db: Session,
    upload: Upload,
    user_id: str,
    target_language: str = "en",
    num_themes: Optional[int] = None,
    llm_client: Optional[LLMClient] = None,
) -> Analysis:
    settings = get_settings()
    llm = llm_client or LLMClient(settings)
    llm.ensure_configured()

    valid_rows = (
        db.query(
            Feedback.feedback_id,
            Feedback.question,
            Feedback.original_response,
            Feedback.normalized_response,
            Feedback.translated_response,
            Feedback.language,
            Feedback.response_date,
        )
        .filter(Feedback.upload_id == upload.upload_id, Feedback.is_valid.is_(True))
        .order_by(Feedback.created_at.asc())
        .all()
    )
    if not valid_rows:
        raise ValueError("No valid open-ended feedback responses found in this upload.")

    upload.processing_status = "processing"
    upload.progress_message = f"Analyzing 0 / {len(valid_rows)} responses..."
    upload.error_message = None
    db.commit()

    def _on_batch_progress(done: int, total: int) -> None:
        upload.progress_message = f"Analyzing sentiment & aspects: {done} / {total} responses..."
        db.commit()

    try:
        batch_input = [
            {
                "index": idx,
                "question": row.question or "General Feedback",
                "text": row.normalized_response or row.original_response,
                "language": row.language,
            }
            for idx, row in enumerate(valid_rows)
        ]

        sent_outputs = analyze_sentiment_batch(
            items=batch_input,
            llm=llm,
            target_language=target_language,
            progress_cb=_on_batch_progress,
        )
        del batch_input

        working_records: List[Dict[str, Any]] = []
        lang_counts: Counter = Counter()

        for row, s_res in zip(valid_rows, sent_outputs):
            lang_counts[row.language] += 1
            working_records.append(
                {
                    "feedback_id": row.feedback_id,
                    "question": row.question,
                    "original_response": row.original_response,
                    "normalized_response": row.normalized_response,
                    "translated_text": s_res.get("translated_text") or row.translated_response,
                    "language": row.language,
                    "overall_sentiment": s_res["overall_sentiment"],
                    "confidence": s_res["confidence"],
                    "aspects": s_res["aspects"],
                    "is_complaint": s_res["is_complaint"],
                    "is_highlight": s_res["is_highlight"],
                    "is_suggestion": s_res["is_suggestion"],
                    "suggestion_text": s_res.get("suggestion_text"),
                    "response_date": row.response_date,
                }
            )
        del sent_outputs, valid_rows
        gc.collect()

        agg = aggregate_sentiment_and_aspects(working_records)
        upload.progress_message = "Extracting semantic themes..."
        db.commit()
        theme_details, assigned_themes = extract_themes(
            records=working_records,
            llm=llm,
            target_language=target_language,
            num_themes=num_themes,
        )

        feedback_updates = []
        for rec, tname in zip(working_records, assigned_themes):
            rec["assigned_theme"] = tname
            upd: Dict[str, Any] = {
                "feedback_id": rec["feedback_id"],
                "overall_sentiment": rec["overall_sentiment"],
                "sentiment_confidence": rec["confidence"],
                "aspect_sentiments": rec["aspects"],
                "assigned_theme": tname,
            }
            if rec.get("translated_text"):
                upd["translated_response"] = rec["translated_text"]
            feedback_updates.append(upd)
        del assigned_themes

        for i in range(0, len(feedback_updates), 2500):
            db.bulk_update_mappings(Feedback, feedback_updates[i : i + 2500])
        del feedback_updates
        gc.collect()

        # Compute temporal metrics from dated records cleanly in low memory
        class _TempRow:
            __slots__ = ("response_date", "is_valid", "overall_sentiment", "assigned_theme")
            def __init__(self, r: Dict[str, Any]):
                self.response_date = r.get("response_date")
                self.is_valid = True
                self.overall_sentiment = r.get("overall_sentiment")
                self.assigned_theme = r.get("assigned_theme")

        dated_proxy = [_TempRow(r) for r in working_records if r.get("response_date") is not None]
        keywords_data = extract_keywords_and_phrases(working_records)
        temporal_data = _compute_temporal_results(dated_proxy)
        del dated_proxy

        upload.progress_message = "Generating complaints, highlights & recommendations..."
        db.commit()
        synth = generate_complaints_highlights_and_recommendations(
            records=working_records,
            sentiment_results=agg["sentiment_results"],
            theme_results=theme_details,
            aspect_results=agg["aspect_results"],
            llm=llm,
            target_language=target_language,
        )

        sentiment_payload = dict(agg["sentiment_results"])
        sentiment_payload["conclusion"] = synth.get("conclusion", "")
        sentiment_payload["strengths"] = synth.get("strengths", [])
        sentiment_payload["weaknesses"] = synth.get("weaknesses", [])
        sentiment_payload["improvements"] = synth.get("improvements", [])

        analysis = Analysis(
            upload_id=upload.upload_id,
            user_id=user_id,
            overall_summary=synth["overall_summary"],
            sentiment_results=sentiment_payload,
            theme_results=theme_details,
            aspect_results=agg["aspect_results"],
            complaint_results=synth["complaint_results"],
            highlight_results=synth["highlight_results"],
            suggestion_results=synth["suggestion_results"],
            keyword_results=keywords_data,
            temporal_results=temporal_data,
            recommendations=synth["recommendations"],
            language_distribution=[{"language": k, "count": v} for k, v in lang_counts.most_common()],
            target_language=target_language,
            llm_provider=settings.LLM_PROVIDER,
            llm_model=settings.LLM_MODEL,
            analysis_limitations=synth["analysis_limitations"],
            status="completed",
            created_at=datetime.now(timezone.utc),
        )
        db.add(analysis)
        db.flush()

        for td in theme_details:
            db.add(
                ThemeDetail(
                    analysis_id=analysis.analysis_id,
                    theme_name=td["theme_name"],
                    description=td.get("description", ""),
                    frequency=td["frequency"],
                    percentage=td["percentage"],
                    sentiment_distribution=td["sentiment_distribution"],
                    representative_feedback=td.get("representative_feedback", []),
                    main_insights=td.get("main_insights", []),
                )
            )

        upload.processing_status = "completed"
        upload.progress_message = None
        db.commit()
        db.refresh(analysis)
        return analysis

    except Exception as exc:
        logger.exception("Analysis failed for upload %s", upload.upload_id)
        upload.processing_status = "failed"
        upload.error_message = str(exc)[:500]
        db.commit()
        raise
