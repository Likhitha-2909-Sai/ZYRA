import json
from typing import Any, Dict, List

from app.services.llm_client import LLMClient


def build_comparison_data(
    analyses_with_meta: List[Dict[str, Any]],
    llm: LLMClient,
    comparison_type: str = "events",
    motive: str = "",
) -> Dict[str, Any]:
    """
    Compares 2+ analyses (different events or different phases of an event)
    guided by the organizer's stated comparison motive.
    Always normalizes using percentages and displays sample sizes so uneven datasets
    are never misrepresented.
    """
    llm.ensure_configured()
    if len(analyses_with_meta) < 2:
        raise ValueError("At least two analyses are required for comparison.")
    clean_motive = (motive or "").strip()
    if len(clean_motive) < 5:
        raise ValueError("Comparison motive is required before generating a comparison.")

    series: List[Dict[str, Any]] = []
    all_themes_set = set()
    all_aspects_set = set()

    for item in analyses_with_meta:
        label = item["label"]
        a = item["analysis"]
        sent = a.sentiment_results or {}
        pct = sent.get("percentages", {})
        counts = sent.get("counts", {})
        total = int(sent.get("total", 0))
        themes = a.theme_results or []
        aspects = a.aspect_results or []
        complaints = a.complaint_results or []

        theme_pct_map = {}
        for t in themes:
            tname = t["theme_name"]
            all_themes_set.add(tname)
            theme_pct_map[tname] = {
                "frequency": t.get("frequency", 0),
                "percentage": t.get("percentage", 0.0),
                "sentiment_distribution": t.get("sentiment_distribution", {}),
            }

        aspect_map = {}
        for asp in aspects:
            aname = asp["aspect"]
            all_aspects_set.add(aname)
            aspect_map[aname] = {
                "total": asp.get("total", 0),
                "positive_pct": asp.get("positive_pct", 0.0),
                "negative_pct": asp.get("negative_pct", 0.0),
                "neutral_pct": asp.get("neutral_pct", 0.0),
            }

        complaint_total = sum(int(c.get("affected_count", 0)) for c in complaints)
        complaint_rate_pct = round((complaint_total / total) * 100, 1) if total > 0 else 0.0

        series.append(
            {
                "analysis_id": a.analysis_id,
                "event_id": item["event_id"],
                "label": label,
                "sample_size": total,
                "positive_pct": pct.get("positive", 0.0),
                "negative_pct": pct.get("negative", 0.0),
                "neutral_pct": pct.get("neutral", 0.0),
                "mixed_pct": pct.get("mixed", 0.0),
                "counts": counts,
                "complaint_count": len(complaints),
                "complaint_mentions": complaint_total,
                "complaint_rate_pct": complaint_rate_pct,
                "themes": theme_pct_map,
                "aspects": aspect_map,
                "top_complaints": [c.get("title") for c in complaints[:5]],
            }
        )

    first_themes = set(series[0]["themes"].keys())
    last_themes = set(series[-1]["themes"].keys())
    common_themes = sorted(set.intersection(*(set(s["themes"].keys()) for s in series)))
    emerging_themes = sorted(last_themes - first_themes)
    disappearing_themes = sorted(first_themes - last_themes)

    theme_heatmap: List[Dict[str, Any]] = []
    for tname in sorted(all_themes_set):
        row: Dict[str, Any] = {"theme": tname}
        for s in series:
            row[s["label"]] = s["themes"].get(tname, {}).get("percentage", 0.0)
        theme_heatmap.append(row)

    aspect_comparison: List[Dict[str, Any]] = []
    for aname in sorted(all_aspects_set):
        row = {"aspect": aname}
        for s in series:
            row[f"{s['label']}_positive_pct"] = s["aspects"].get(aname, {}).get("positive_pct", 0.0)
            row[f"{s['label']}_negative_pct"] = s["aspects"].get(aname, {}).get("negative_pct", 0.0)
        aspect_comparison.append(row)

    llm_input = {
        "comparison_type": comparison_type,
        "comparison_motive": clean_motive[:260],
        "series": [
            {
                "label": s["label"],
                "sample_size": s["sample_size"],
                "positive_pct": s["positive_pct"],
                "negative_pct": s["negative_pct"],
                "neutral_pct": s["neutral_pct"],
                "mixed_pct": s["mixed_pct"],
                "complaint_rate_pct": s["complaint_rate_pct"],
                "top_complaints": s["top_complaints"][:4],
                "top_themes": dict(list({k: v["percentage"] for k, v in s["themes"].items()}.items())[:6]),
                "top_aspects": {
                    ak: {"pos%": av["positive_pct"], "neg%": av["negative_pct"]}
                    for ak, av in list(s["aspects"].items())[:6]
                },
            }
            for s in series
        ],
        "common_themes": common_themes[:8],
        "emerging_themes": emerging_themes[:6],
        "disappearing_themes": disappearing_themes[:6],
    }

    system_prompt = (
        "You are ZYRA's comparative workshop analytics expert. "
        "Evaluate datasets strictly against the COMPARISON MOTIVE using normalized percentages and sample sizes. "
        "Return strict compact JSON."
    )
    user_prompt = (
        f"Motive: \"{clean_motive[:260]}\"\n"
        "Return compact JSON:\n"
        "{written_summary (3-4 sentences citing % shifts and sample sizes), "
        "improvements (array of short strings), declines (array of short strings), "
        "meaningful_differences (array of short strings), remaining_issues (array of short strings), "
        "recommendations: [{title, priority ('high'|'medium'|'low'), rationale, suggested_action}], "
        "conclusion (2-3 sentence verdict on motive)}.\n\n"
        f"Metrics:\n{json.dumps(llm_input, ensure_ascii=False)}"
    )

    narrative = llm.chat_json(system_prompt=system_prompt, user_prompt=user_prompt, temperature=0.15, max_tokens=850)
    if not isinstance(narrative, dict):
        narrative = {}

    return {
        "comparison_type": comparison_type,
        "motive": clean_motive,
        "series": series,
        "common_themes": common_themes,
        "emerging_themes": emerging_themes,
        "disappearing_themes": disappearing_themes,
        "theme_heatmap": theme_heatmap,
        "aspect_comparison": aspect_comparison,
        "written_summary": narrative.get("written_summary", ""),
        "improvements": narrative.get("improvements", []),
        "declines": narrative.get("declines", []),
        "meaningful_differences": narrative.get("meaningful_differences", []),
        "remaining_issues": narrative.get("remaining_issues", []),
        "recommendations": narrative.get("recommendations", []),
        "conclusion": narrative.get("conclusion", ""),
    }
