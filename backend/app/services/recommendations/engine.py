import json
import logging
from typing import Any, Dict, List

from app.services.llm_client import LLMClient

logger = logging.getLogger(__name__)


def generate_complaints_highlights_and_recommendations(
    records: List[Dict[str, Any]],
    sentiment_results: Dict[str, Any],
    theme_results: List[Dict[str, Any]],
    aspect_results: List[Dict[str, Any]],
    llm: LLMClient,
    target_language: str = "en",
) -> Dict[str, Any]:
    """
    Uses compact two-stage grounded LLM synthesis over aggregated metrics and representative
    samples so datasets of any size stay within strict LLM output-token limits.
    """
    llm.ensure_configured()

    negative_or_mixed: List[Dict[str, Any]] = []
    positives: List[Dict[str, Any]] = []
    suggestions_raw: List[Dict[str, Any]] = []

    for r in records:
        if len(negative_or_mixed) < 18 and (r.get("overall_sentiment") in {"negative", "mixed"} or r.get("is_complaint")):
            negative_or_mixed.append({
                "theme": r.get("assigned_theme"),
                "sentiment": r.get("overall_sentiment"),
                "text": (r.get("translated_text") or r["original_response"])[:160],
            })
        if len(positives) < 14 and (r.get("overall_sentiment") == "positive" or r.get("is_highlight")):
            positives.append({
                "theme": r.get("assigned_theme"),
                "text": (r.get("translated_text") or r["original_response"])[:140],
            })
        if len(suggestions_raw) < 14 and r.get("is_suggestion"):
            suggestions_raw.append({
                "theme": r.get("assigned_theme"),
                "suggestion": (r.get("suggestion_text") or r.get("translated_text") or r["original_response"])[:140],
            })
        if len(negative_or_mixed) >= 18 and len(positives) >= 14 and len(suggestions_raw) >= 14:
            break

    system_prompt = (
        "You are an academic and corporate workshop analytics advisor. "
        "Synthesize ONLY what is directly supported by the provided participant feedback data. "
        "NEVER invent participant opinions, counts, complaints, or recommendations that lack supporting evidence. "
        "Return strict compact JSON."
    )

    # Stage 1: Complaints (deduplicated), Highlights, Suggestions
    stage1_context = {
        "total_responses": len(records),
        "negative_and_mixed_samples": negative_or_mixed[:16],
        "positive_samples": positives[:12],
        "participant_suggestions": suggestions_raw[:12],
    }
    stage1_prompt = (
        f"Target language code: {target_language}.\n"
        "Return compact JSON with keys:\n"
        "1. complaints: array of up to 6 unique non-duplicate complaints {title, category, description, severity ('high'|'medium'|'low'), affected_count (int), related_aspect, supporting_feedback (up to 2 short quotes)}.\n"
        "2. highlights: array of up to 5 highlights {title, category, description, positive_count (int), supporting_feedback (up to 2 short quotes)}.\n"
        "3. suggestions: array of up to 5 suggestions {category, frequency (int), summary, supporting_feedback (1 quote), recommended_action}.\n\n"
        f"Context:\n{json.dumps(stage1_context, ensure_ascii=False)}"
    )
    parsed1 = llm.chat_json(system_prompt=system_prompt, user_prompt=stage1_prompt, temperature=0.15, max_tokens=850)
    if not isinstance(parsed1, dict):
        parsed1 = {}

    raw_complaints = parsed1.get("complaints") or []
    seen_titles = set()
    complaints = []
    for c in raw_complaints:
        norm_title = " ".join(str(c.get("title", "")).lower().split())
        if not norm_title or norm_title in seen_titles:
            continue
        seen_titles.add(norm_title)
        complaints.append(c)

    severity_rank = {"high": 3, "medium": 2, "low": 1}
    complaints = sorted(
        complaints,
        key=lambda c: (severity_rank.get(str(c.get("severity", "low")).lower(), 1), int(c.get("affected_count", 0))),
        reverse=True,
    )

    # Stage 2: Executive Summary, Recommendations, Conclusion (Strengths/Weaknesses/Improvements)
    stage2_context = {
        "total_responses": len(records),
        "sentiment_summary": sentiment_results,
        "themes": [
            {
                "theme_name": t["theme_name"],
                "frequency": t["frequency"],
                "percentage": t["percentage"],
                "sentiment_distribution": t["sentiment_distribution"],
            }
            for t in theme_results[:10]
        ],
        "aspects": aspect_results[:8],
        "top_complaints": [c.get("title") for c in complaints[:6]],
        "top_highlights": [h.get("title") for h in (parsed1.get("highlights") or [])[:5]],
    }
    stage2_prompt = (
        f"Target language code: {target_language}.\n"
        "Return compact JSON with keys:\n"
        "1. overall_summary: 3-4 sentence executive summary grounded in the numbers and themes.\n"
        "2. recommendations: array of up to 5 recommendations {title, explanation, related_theme, supporting_feedback (1 short quote), frequency_of_concern (int), priority ('high'|'medium'|'low'), suggested_action}.\n"
        "3. conclusion: 2-3 sentence overall workshop performance conclusion.\n"
        "4. strengths: array of 2-4 short verified workshop strengths.\n"
        "5. weaknesses: array of 2-4 short verified workshop weaknesses.\n"
        "6. improvements: array of 2-4 concrete future improvements.\n"
        "7. analysis_limitations: 1 short sentence about dataset scope.\n\n"
        f"Context:\n{json.dumps(stage2_context, ensure_ascii=False)}"
    )
    parsed2 = llm.chat_json(system_prompt=system_prompt, user_prompt=stage2_prompt, temperature=0.15, max_tokens=850)
    if not isinstance(parsed2, dict):
        parsed2 = {}

    def _to_str_list(val: Any) -> List[str]:
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        if isinstance(val, str) and val.strip():
            return [val.strip()]
        return []

    raw_recs = parsed2.get("recommendations") or []
    normalized_recs: List[Dict[str, Any]] = []
    if isinstance(raw_recs, list):
        for r in raw_recs:
            if isinstance(r, str):
                normalized_recs.append({
                    "title": r[:80],
                    "explanation": r,
                    "related_theme": theme_results[0]["theme_name"] if theme_results else "General Feedback",
                    "supporting_feedback": [],
                    "frequency_of_concern": 1,
                    "priority": "medium",
                    "suggested_action": r,
                })
            elif isinstance(r, dict):
                prio = str(r.get("priority", "medium")).lower().strip()
                if prio not in {"high", "medium", "low"}:
                    prio = "medium"
                try:
                    freq_val = int(r.get("frequency_of_concern", 1))
                except (TypeError, ValueError):
                    freq_val = 1
                normalized_recs.append({
                    "title": str(r.get("title") or "Workshop Improvement Action").strip(),
                    "explanation": str(r.get("explanation") or "").strip(),
                    "related_theme": str(r.get("related_theme") or "General Feedback").strip(),
                    "supporting_feedback": _to_str_list(r.get("supporting_feedback")),
                    "frequency_of_concern": max(0, freq_val),
                    "priority": prio,
                    "suggested_action": str(r.get("suggested_action") or r.get("explanation") or "").strip(),
                })

    # Grounded deterministic fallback if the LLM omitted recommendations
    if not normalized_recs and complaints:
        for c in complaints[:4]:
            normalized_recs.append({
                "title": f"Address: {c.get('title', 'Recurring Issue')}",
                "explanation": str(c.get("description") or "Reported across participant feedback."),
                "related_theme": str(c.get("related_aspect") or c.get("category") or "General"),
                "supporting_feedback": _to_str_list(c.get("supporting_feedback"))[:2],
                "frequency_of_concern": int(c.get("affected_count", 1) or 1),
                "priority": str(c.get("severity") or "medium").lower(),
                "suggested_action": f"Review and resolve concerns around {c.get('title', 'this issue')} before the next cohort.",
            })

    normalized_highlights = []
    for h in (parsed1.get("highlights") or []):
        if isinstance(h, dict):
            normalized_highlights.append({
                **h,
                "supporting_feedback": _to_str_list(h.get("supporting_feedback")),
                "positive_count": int(h.get("positive_count", 0) or 0),
            })

    normalized_suggestions = []
    for s in (parsed1.get("suggestions") or []):
        if isinstance(s, dict):
            normalized_suggestions.append({
                **s,
                "supporting_feedback": _to_str_list(s.get("supporting_feedback")),
                "frequency": int(s.get("frequency", 1) or 1),
            })

    return {
        "overall_summary": str(parsed2.get("overall_summary") or "Analysis completed on uploaded open-ended feedback."),
        "complaint_results": complaints,
        "highlight_results": normalized_highlights,
        "suggestion_results": normalized_suggestions,
        "recommendations": normalized_recs,
        "conclusion": str(parsed2.get("conclusion") or parsed2.get("overall_summary") or "Workshop feedback analysis completed."),
        "strengths": _to_str_list(parsed2.get("strengths")),
        "weaknesses": _to_str_list(parsed2.get("weaknesses")),
        "improvements": _to_str_list(parsed2.get("improvements")),
        "analysis_limitations": str(
            parsed2.get("analysis_limitations")
            or f"Analysis reflects {len(records)} valid open-ended responses uploaded by the organizer."
        ),
    }
