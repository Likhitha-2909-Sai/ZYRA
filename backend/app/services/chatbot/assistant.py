import json
import re
from typing import Any, Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.models.models import Analysis, Feedback, Upload
from app.services.llm_client import LLMClient

ZYRA_APP_GUIDE = """
ZYRA Application Guide (for navigation, workflow, and troubleshooting questions):
- Navigation Sidebar: Overview (/dashboard), Upload Feedback (/dashboard/upload), My Events (/dashboard/events), Analysis Dashboard (/dashboard/analysis), Theme Explorer (/dashboard/themes), Complaint Analysis (/dashboard/complaints), AI Recommendations (/dashboard/recommendations), Comparison Reports (/dashboard/comparisons), Zyra AI Assistant (/dashboard/assistant), Report History (/dashboard/history), Settings (/dashboard/settings).
- Single-File Upload (/dashboard/upload): Accepts strictly ONE open-ended feedback file at a time (CSV, XLS, XLSX, PDF, or DOCX, max 50 MB). After uploading, preview rows, map Question/Feedback columns, and click Confirm & Run AI Analysis.
- Comparison Reports (/dashboard/comparisons): Supports uploading TWO OR MORE files simultaneously (or comparing 2+ completed analyses). Requires filling in the mandatory comparison motive ("What is the purpose of this comparison?") before starting.
- PDF Reports: Downloadable from Analysis Dashboard and Comparison Reports (or Report History). Analysis PDFs start with ZYRA branding, metadata, and exact Original Participant Responses, followed by Executive Summary, Pie Chart, Aspect Analysis, deduplicated Complaints + Bar Chart, Highlights, Suggestions, AI Recommendations, and end strictly with the Conclusion.
- Languages: Supports English (en), Telugu (te), Hindi (hi), Tamil (ta), Kannada (kn), and Malayalam (ml). Original responses are always preserved verbatim.
- Troubleshooting: If AI analysis or chat returns an API key error, verify LLM_API_KEY, LLM_BASE_URL, and LLM_MODEL in backend/.env and restart uvicorn. If microphone speech input is unavailable, check browser microphone permissions (Chrome/Edge recommended) or type directly in the chat box.
"""


def retrieve_relevant_feedback(
    query: str,
    feedback_rows: List[Feedback],
    top_k: int = 12,
) -> List[Dict[str, Any]]:
    if not feedback_rows:
        return []

    corpus = [
        f"{row.assigned_theme or ''} {row.overall_sentiment or ''} "
        f"{row.translated_response or ''} {row.original_response}"
        for row in feedback_rows
    ]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    try:
        mat = vectorizer.fit_transform(corpus + [query])
        sims = cosine_similarity(mat[-1:], mat[:-1]).flatten()
    except ValueError:
        sims = np.zeros(len(feedback_rows))

    ranked_indices = np.argsort(sims)[::-1][:top_k]
    results: List[Dict[str, Any]] = []
    for idx in ranked_indices:
        row = feedback_rows[int(idx)]
        results.append(
            {
                "feedback_id": row.feedback_id,
                "sentiment": row.overall_sentiment,
                "theme": row.assigned_theme,
                "language": row.language,
                "original_response": row.original_response[:320],
                "score": round(float(sims[int(idx)]), 3),
            }
        )
    return results


def _clean_human_text(text: str) -> str:
    """Removes markdown asterisks, headings, and backticks so chat and TTS sound natural."""
    if not text:
        return ""
    # Strip markdown heading prefixes like ## Title
    out = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", text)
    # Strip bold/italic wrappers (**text**, *text*, __text__)
    out = re.sub(r"\*{1,3}([^*\n]+)\*{1,3}", r"\1", out)
    out = re.sub(r"_{1,2}([^_\n]+)_{1,2}", r"\1", out)
    # Convert markdown bullet prefixes (* item or - item) to clean bullet dot
    out = re.sub(r"(?m)^\s*[\*\-]\s+", "• ", out)
    # Remove any leftover stray asterisks or inline backticks
    out = out.replace("*", "").replace("`", "")
    # Collapse excessive blank lines
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def answer_feedback_question(
    db: Session,
    user_id: str,
    query: str,
    scope: str,
    analysis_ids: List[str],
    language: str,
    llm: LLMClient,
) -> Dict[str, Any]:
    llm.ensure_configured()

    q_base = db.query(Analysis).filter(Analysis.user_id == user_id)
    if scope in {"current", "selected"} and analysis_ids:
        analyses = q_base.filter(Analysis.analysis_id.in_(analysis_ids)).order_by(Analysis.created_at.desc()).all()
    else:
        analyses = q_base.order_by(Analysis.created_at.desc()).limit(10).all()

    retrieved: List[Dict[str, Any]] = []
    structured_reports: List[Dict[str, Any]] = []

    if analyses:
        upload_ids = [a.upload_id for a in analyses]
        feedback_rows = (
            db.query(Feedback)
            .filter(Feedback.upload_id.in_(upload_ids), Feedback.is_valid.is_(True))
            .all()
        )
        uploads_map = {
            u.upload_id: u
            for u in db.query(Upload).filter(Upload.upload_id.in_(upload_ids)).all()
        }
        retrieved = retrieve_relevant_feedback(query, feedback_rows, top_k=14)

        for a in analyses:
            up = uploads_map.get(a.upload_id)
            structured_reports.append(
                {
                    "analysis_id": a.analysis_id,
                    "filename": up.filename if up else "Unknown",
                    "event_id": up.event_id if up else None,
                    "overall_summary": a.overall_summary,
                    "sentiment_results": a.sentiment_results,
                    "themes": [
                        {
                            "theme_name": t.get("theme_name"),
                            "frequency": t.get("frequency"),
                            "percentage": t.get("percentage"),
                            "sentiment_distribution": t.get("sentiment_distribution"),
                        }
                        for t in (a.theme_results or [])
                    ],
                    "complaints": a.complaint_results[:8] if a.complaint_results else [],
                    "highlights": a.highlight_results[:6] if a.highlight_results else [],
                    "suggestions": a.suggestion_results[:6] if a.suggestion_results else [],
                    "recommendations": a.recommendations[:8] if a.recommendations else [],
                }
            )

    lang_names = {
        "en": "English",
        "te": "Telugu script (తెలుగు)",
        "hi": "Hindi Devanagari script (हिन्दी)",
        "ta": "Tamil script (தமிழ்)",
        "kn": "Kannada script (ಕನ್ನಡ)",
        "ml": "Malayalam script (മലയാളം)",
    }
    target_lang_label = lang_names.get((language or "en").lower().strip(), "English")

    system_prompt = (
        "You are 'Zyra AI', the official intelligent assistant for the ZYRA Workshop Feedback Sentiment & Theme Analyzer. "
        "You help users with two things:\n"
        "1. Answering questions about their uploaded workshop feedback, sentiment results, themes, complaints, comparisons, and reports — "
        "using ONLY the provided structured reports and retrieved participant responses. NEVER fabricate statistics, quotes, themes, or comparison results. "
        "If no analyses exist or the requested data is not in the dataset, state so honestly.\n"
        "2. Helping users navigate ZYRA, upload single vs. comparison datasets, interpret charts/PDFs, and troubleshoot issues using the ZYRA Application Guide below.\n\n"
        "Formatting Rules (CRITICAL):\n"
        "- Write in warm, natural, human-friendly plain sentences or simple numbered lists (1., 2., 3.).\n"
        "- NEVER use markdown asterisks (* or **), hashtags (#), underscores for emphasis, or backticks.\n"
        f"- OUTPUT LANGUAGE (CRITICAL): Write 100% of your entire reply naturally in {target_lang_label}. "
        "Translate all headings, explanations, and recommendations into that language (only keep exact short quoted participant phrases or proper names if needed).\n\n"
        f"{ZYRA_APP_GUIDE}"
    )

    user_prompt = (
        f"User Question: {query}\n\n"
        f"Authorized Structured Reports ({len(structured_reports)} loaded):\n{json.dumps(structured_reports, ensure_ascii=False)}\n\n"
        f"Top Semantically Matched Participant Feedback Snippets:\n{json.dumps(retrieved, ensure_ascii=False)}"
    )

    answer = llm.chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        max_tokens=800,
    )

    return {
        "response": _clean_human_text(answer),
        "sources": retrieved[:6],
    }
