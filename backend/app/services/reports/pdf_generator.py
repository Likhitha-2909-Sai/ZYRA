from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PURPLE_DARK = colors.HexColor("#094D48")
PURPLE_PRIMARY = colors.HexColor("#0D7A72")
PURPLE_ELECTRIC = colors.HexColor("#14B8A6")
PURPLE_LIGHT = colors.HexColor("#F2FBF9")
LAVENDER = colors.HexColor("#99F6E4")
SOFT_PINK = colors.HexColor("#2DD4BF")
GREEN = colors.HexColor("#16A34A")
RED = colors.HexColor("#E35D6A")
GRAY = colors.HexColor("#F59E0B")
TEXT_DARK = colors.HexColor("#0F172A")


def _register_fonts() -> Tuple[str, str]:
    """Registers Unicode TrueType fonts (Nirmala UI on Windows, Noto/DejaVu on Linux containers)."""
    nirmala_path = Path(r"C:\Windows\Fonts\Nirmala.ttc")
    if nirmala_path.exists():
        try:
            if "ZyraBody" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("ZyraBody", str(nirmala_path), subfontIndex=0))
            if "ZyraBold" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("ZyraBold", str(nirmala_path), subfontIndex=1))
            return "ZyraBody", "ZyraBold"
        except Exception:
            pass

    linux_candidates = [
        (Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"), Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf")),
        (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    ]
    for reg_path, bold_path in linux_candidates:
        if reg_path.exists():
            try:
                if "ZyraBody" not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont("ZyraBody", str(reg_path)))
                if bold_path.exists() and "ZyraBold" not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont("ZyraBold", str(bold_path)))
                return "ZyraBody", ("ZyraBold" if "ZyraBold" in pdfmetrics.getRegisteredFontNames() else "ZyraBody")
            except Exception:
                pass
    return "Helvetica", "Helvetica-Bold"


LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "brand_sub": "ZYRA — Workshop Feedback Sentiment & Theme Analyzer",
        "event": "Event / Workshop",
        "filename": "Uploaded Filename",
        "analysis_date": "Analysis Date",
        "valid_count": "Total Valid Responses",
        "sec_responses": "Original Participant Responses",
        "sec_exec": "Executive Summary",
        "sec_sentiment": "Sentiment Analysis — Pie Chart (Positive, Negative & Neutral)",
        "sec_aspects": "Aspect-Level Sentiment Analysis",
        "sec_complaints": "Recurring Complaints",
        "sec_complaint_chart": "Theme Analysis — Frequency Bar Chart",
        "sec_highlights": "Highlights",
        "sec_suggestions": "Participant Suggestions",
        "sec_ai_recs": "AI-Recommended Suggestions",
        "sec_conclusion": "Conclusion — Overall Workshop Performance",
        "strengths": "Strengths",
        "weaknesses": "Weaknesses",
        "improvements": "Improvements",
        "positive": "Positive",
        "negative": "Negative",
        "neutral": "Neutral",
        "none_responses": "No valid participant responses available.",
        "none_aspects": "No aspect-level sentiments extracted.",
        "none_complaints": "No recurring complaints identified.",
        "none_highlights": "No specific highlights recorded.",
        "none_suggestions": "No participant suggestions detected.",
        "none_recs": "No AI recommendations generated.",
        "cmp_title": "ZYRA Workshop Comparison Report",
        "cmp_motive": "Purpose of Comparison (Motive)",
        "cmp_summary": "Comparative Summary",
        "cmp_chart": "Normalized Sentiment Comparison (%)",
        "cmp_improvements": "Identified Improvements",
        "cmp_declines": "Identified Declines & Remaining Issues",
        "cmp_differences": "Meaningful Differences",
        "cmp_recs": "Motive-Relevant Recommendations",
        "cmp_conclusion": "Conclusion",
    },
    "hi": {
        "brand_sub": "ZYRA — कार्यशाला फीडबैक भावना एवं विषय विश्लेषक",
        "event": "कार्यक्रम / कार्यशाला",
        "filename": "अपलोड की गई फ़ाइल",
        "analysis_date": "विश्लेषण तिथि",
        "valid_count": "कुल मान्य प्रतिक्रियाएँ",
        "sec_responses": "मूल प्रतिभागी प्रतिक्रियाएँ",
        "sec_exec": "कार्यकारी सारांश",
        "sec_sentiment": "भावना विश्लेषण — पाई चार्ट (सकारात्मक, नकारात्मक और तटस्थ)",
        "sec_aspects": "पहलू-स्तरीय भावना विश्लेषण",
        "sec_complaints": "दोहराई जाने वाली शिकायतें",
        "sec_complaint_chart": "थीम विश्लेषण — आवृत्ति बार चार्ट",
        "sec_highlights": "प्रमुख आकर्षण",
        "sec_suggestions": "प्रतिभागी सुझाव",
        "sec_ai_recs": "एआई-अनुशंसित सुझाव",
        "sec_conclusion": "निष्कर्ष — समग्र कार्यशाला प्रदर्शन",
        "strengths": "मज़बूत पक्ष",
        "weaknesses": "कमज़ोरियाँ",
        "improvements": "सुधार के क्षेत्र",
        "positive": "सकारात्मक",
        "negative": "नकारात्मक",
        "neutral": "तटस्थ",
        "none_responses": "कोई मान्य प्रतिभागी प्रतिक्रिया उपलब्ध नहीं है।",
        "none_aspects": "कोई पहलू-स्तरीय भावना प्राप्त नहीं हुई।",
        "none_complaints": "कोई दोहराई जाने वाली शिकायत नहीं मिली।",
        "none_highlights": "कोई विशेष आकर्षण दर्ज नहीं हुआ।",
        "none_suggestions": "कोई प्रतिभागी सुझाव प्राप्त नहीं हुआ।",
        "none_recs": "कोई एआई अनुशंसा उत्पन्न नहीं हुई।",
        "cmp_title": "ZYRA कार्यशाला तुलना रिपोर्ट",
        "cmp_motive": "तुलना का उद्देश्य",
        "cmp_summary": "तुलनात्मक सारांश",
        "cmp_chart": "मानकीकृत भावना तुलना (%)",
        "cmp_improvements": "पहचाने गए सुधार",
        "cmp_declines": "गिरावट और शेष मुद्दे",
        "cmp_differences": "मुख्य अंतर",
        "cmp_recs": "उद्देश्य-आधारित अनुशंसाएँ",
        "cmp_conclusion": "निष्कर्ष",
    },
    "te": {
        "brand_sub": "ZYRA — వర్క్‌షాప్ ఫీడ్‌బ్యాక్ సెంటిమెంట్ & థీమ్ విశ్లేషకుడు",
        "event": "కార్యక్రమం / వర్క్‌షాప్",
        "filename": "అప్‌లోడ్ చేసిన ఫైల్ పేరు",
        "analysis_date": "విశ్లేషణ తేదీ",
        "valid_count": "మొత్తం చెల్లుబాటు అయ్యే స్పందనలు",
        "sec_responses": "అసలు పాల్గొనేవారి స్పందనలు",
        "sec_exec": "కార్యనిర్వాహక సారాంశం",
        "sec_sentiment": "సెంటిమెంట్ విశ్లేషణ — పై చార్ట్ (పాజిటివ్, నెగటివ్ మరియు న్యూట్రల్)",
        "sec_aspects": "అంశాల వారీ సెంటిమెంట్ విశ్లేషణ",
        "sec_complaints": "పునరావృత ఫిర్యాదులు",
        "sec_complaint_chart": "థీమ్ విశ్లేషణ — ఫ్రీక్వెన్సీ బార్ చార్ట్",
        "sec_highlights": "ముఖ్య విశేషాలు",
        "sec_suggestions": "పాల్గొనేవారి సూచనలు",
        "sec_ai_recs": "AI సిఫార్సు చేసిన సూచనలు",
        "sec_conclusion": "ముగింపు — మొత్తం వర్క్‌షాప్ పనితీరు",
        "strengths": "బలాలు",
        "weaknesses": "బలహీనతలు",
        "improvements": "మెరుగుదలలు",
        "positive": "పాజిటివ్",
        "negative": "నెగటివ్",
        "neutral": "న్యూట్రల్",
        "none_responses": "చెల్లుబాటు అయ్యే స్పందనలు అందుబాటులో లేవు.",
        "none_aspects": "అంశాల వారీ సెంటిమెంట్ కనుగొనబడలేదు.",
        "none_complaints": "పునరావృత ఫిర్యాదులు కనుగొనబడలేదు.",
        "none_highlights": "ప్రత్యేక విశేషాలు నమోదు కాలేదు.",
        "none_suggestions": "పాల్గొనేవారి సూచనలు గుర్తించబడలేదు.",
        "none_recs": "AI సిఫార్సులు రూపొందించబడలేదు.",
        "cmp_title": "ZYRA వర్క్‌షాప్ తులనాత్మక నివేదిక",
        "cmp_motive": "పోలిక ఉద్దేశ్యం",
        "cmp_summary": "తులనాత్మక సారాంశం",
        "cmp_chart": "శాతం ఆధారిత సెంటిమెంట్ పోలిక (%)",
        "cmp_improvements": "గుర్తించిన మెరుగుదలలు",
        "cmp_declines": "తగ్గుదలలు మరియు మిగిలిన సమస్యలు",
        "cmp_differences": "ముఖ్యమైన తేడాలు",
        "cmp_recs": "ఉద్దేశ్య సంబంధిత సిఫార్సులు",
        "cmp_conclusion": "ముగింపు",
    },
}


def _lbl(language: str) -> Dict[str, str]:
    code = (language or "en").lower().strip()
    return LABELS.get(code, LABELS["en"])


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text or "")), style)


def _zyra_logo_header(subtitle: str, bold_font: str, body_font: str) -> Drawing:
    """Renders the official ZYRA speech-bubble-with-bars emblem matching the web BrandLogo."""
    d = Drawing(470, 52)
    # Speech bubble outline (circle + bottom-left tail)
    d.add(Circle(22, 28, 19, fillColor=colors.white, strokeColor=PURPLE_ELECTRIC, strokeWidth=2.6))
    # 4 ascending/varied analytics bars inside the bubble
    d.add(Rect(11, 20, 3.6, 10, rx=1.5, ry=1.5, fillColor=PURPLE_DARK, strokeColor=PURPLE_DARK))
    d.add(Rect(16.5, 20, 3.6, 15, rx=1.5, ry=1.5, fillColor=PURPLE_PRIMARY, strokeColor=PURPLE_PRIMARY))
    d.add(Rect(22, 20, 3.6, 19, rx=1.5, ry=1.5, fillColor=PURPLE_ELECTRIC, strokeColor=PURPLE_ELECTRIC))
    d.add(Rect(27.5, 20, 3.6, 13, rx=1.5, ry=1.5, fillColor=SOFT_PINK, strokeColor=SOFT_PINK))
    # Application Name & Subtitle
    d.add(String(50, 29, "ZYRA", fontName=bold_font, fontSize=20, fillColor=TEXT_DARK))
    d.add(String(50, 12, subtitle, fontName=body_font, fontSize=9.5, fillColor=PURPLE_PRIMARY))
    return d


def _sentiment_pie_drawing(sentiment_results: Dict[str, Any], lbl: Dict[str, str], body_font: str) -> Drawing:
    """Pie Chart strictly showing Positive, Negative, and Neutral counts."""
    d = Drawing(460, 175)
    counts = sentiment_results.get("counts", {})
    pos = int(counts.get("positive", 0))
    neg = int(counts.get("negative", 0))
    neu = int(counts.get("neutral", 0))
    labels = [lbl["positive"], lbl["negative"], lbl["neutral"]]
    vals = [pos, neg, neu]

    if sum(vals) == 0:
        d.add(String(120, 85, "No Positive/Negative/Neutral sentiment data", fontName=body_font, fontSize=10, fillColor=GRAY))
        return d

    pie = Pie()
    pie.x = 45
    pie.y = 20
    pie.width = 130
    pie.height = 130
    pie.data = vals
    pie.labels = [f"{l}: {v}" if v > 0 else "" for l, v in zip(labels, vals)]
    pie.slices.fontName = body_font
    pie.slices.fontSize = 8
    pie.slices[0].fillColor = GREEN
    pie.slices[1].fillColor = RED
    pie.slices[2].fillColor = GRAY
    pie.slices.strokeWidth = 0.6
    pie.slices.strokeColor = colors.white
    d.add(pie)

    palette = [GREEN, RED, GRAY]
    y_pos = 122
    total = sum(vals) or 1
    for name, val, col in zip(labels, vals, palette):
        pct = round((val / total) * 100, 1)
        d.add(String(235, y_pos, f"■ {name}: {val} ({pct}%)", fontName=body_font, fontSize=10, fillColor=col))
        y_pos -= 24
    return d


def _deduplicate_complaints(complaints: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    unique: List[Dict[str, Any]] = []
    for c in complaints:
        title_key = " ".join(str(c.get("title", "")).lower().split())
        if not title_key or title_key in seen:
            continue
        seen.add(title_key)
        unique.append(c)
    return unique


def _theme_bar_drawing(themes: List[Dict[str, Any]], body_font: str) -> Drawing:
    d = Drawing(470, 195)
    top = themes[:7]
    if not top:
        d.add(String(120, 90, "No theme frequency data", fontName=body_font, fontSize=10, fillColor=GRAY))
        return d

    chart = HorizontalBarChart()
    chart.x = 175
    chart.y = 25
    chart.height = 145
    chart.width = 265
    chart.data = [[int(t.get("frequency", 0)) for t in reversed(top)]]
    chart.categoryAxis.categoryNames = [str(t.get("theme_name", ""))[:28] for t in reversed(top)]
    chart.categoryAxis.labels.fontName = body_font
    chart.categoryAxis.labels.fontSize = 8
    chart.valueAxis.valueMin = 0
    chart.bars[0].fillColor = PURPLE_PRIMARY
    d.add(chart)
    return d


def generate_analysis_pdf(
    output_path: Path,
    event_title: str,
    phase_name: Optional[str],
    upload_filename: str,
    analysis_date: datetime,
    analysis: Any,
    sample_feedback: List[Any],
    language: str = "en",
) -> Path:
    """
    Generates the ZYRA PDF report following the strict required section order:
    Header: ZYRA logo & name, event, filename, analysis date, total valid responses
    1: Executive Summary
    2: Sentiment Analysis — Pie Chart (Positive, Negative, Neutral)
    3: Aspect-Level Sentiment Analysis
    4: Recurring Complaints — Bullet Points (deduplicated)
    5: Theme Analysis — Frequency Bar Chart
    6: Highlights — Bullet Points
    7: Participant Suggestions — Bullet Points
    8: AI-Recommended Suggestions — Bullet Points
    9: Original Participant Responses — Table (Sentiment, Theme, Lang, Original Feedback, Aspects) BEFORE Conclusion
    10: Conclusion — Overall Workshop Performance (STRICTLY LAST; nothing after it)
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    body_font, bold_font = _register_fonts()
    lbl = _lbl(language)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    h2_style = ParagraphStyle(
        "ZyraH2",
        parent=styles["Heading2"],
        fontName=bold_font,
        fontSize=12.5,
        textColor=PURPLE_PRIMARY,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "ZyraBodyStyle",
        parent=styles["BodyText"],
        fontName=body_font,
        fontSize=9.5,
        leading=13.5,
        textColor=TEXT_DARK,
        spaceAfter=5,
    )
    meta_style = ParagraphStyle(
        "ZyraMeta",
        parent=styles["BodyText"],
        fontName=body_font,
        fontSize=9.5,
        leading=13,
        textColor=PURPLE_DARK,
        spaceAfter=3,
    )

    sent = analysis.sentiment_results or {}
    total_valid = int(sent.get("total", len(sample_feedback)))
    aspects = analysis.aspect_results or []
    complaints = _deduplicate_complaints(analysis.complaint_results or [])
    highlights = analysis.highlight_results or []
    suggestions = analysis.suggestion_results or []
    recs = analysis.recommendations or []

    event_display = f"{event_title} ({phase_name})" if phase_name else event_title
    date_display = analysis_date.strftime("%Y-%m-%d %H:%M UTC") if analysis_date else datetime.now(timezone.utc).strftime("%Y-%m-%d")

    story: List[Any] = []

    # 1. ZYRA logo and application name
    story.append(_zyra_logo_header(lbl["brand_sub"], bold_font, body_font))
    story.append(Spacer(1, 8))

    # 2-5. Event/workshop name, Uploaded filename, Analysis date, Total valid responses
    meta_rows = [
        [Paragraph(f"<b>{escape(lbl['event'])}:</b>", meta_style), _p(event_display, meta_style)],
        [Paragraph(f"<b>{escape(lbl['filename'])}:</b>", meta_style), _p(upload_filename, meta_style)],
        [Paragraph(f"<b>{escape(lbl['analysis_date'])}:</b>", meta_style), _p(date_display, meta_style)],
        [Paragraph(f"<b>{escape(lbl['valid_count'])}:</b>", meta_style), _p(str(total_valid), meta_style)],
    ]
    meta_tbl = Table(meta_rows, colWidths=[2.0 * inch, 4.7 * inch])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PURPLE_LIGHT),
                ("GRID", (0, 0), (-1, -1), 0.4, LAVENDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(meta_tbl)
    story.append(Spacer(1, 8))

    # 1. Executive Summary
    story.append(_p(f"1. {lbl['sec_exec']}", h2_style))
    story.append(_p(analysis.overall_summary or "", body_style))

    # 2. Sentiment Analysis — Pie Chart (Positive, Negative and Neutral)
    story.append(_p(f"2. {lbl['sec_sentiment']}", h2_style))
    story.append(_sentiment_pie_drawing(sent, lbl, body_font))
    story.append(Spacer(1, 6))

    # 3. Aspect-Level Sentiment Analysis
    story.append(_p(f"3. {lbl['sec_aspects']}", h2_style))
    if aspects:
        a_data = [[
            Paragraph("<b>Aspect</b>", body_style),
            Paragraph("<b>Total</b>", body_style),
            Paragraph(f"<b>{escape(lbl['positive'])}</b>", body_style),
            Paragraph(f"<b>{escape(lbl['negative'])}</b>", body_style),
            Paragraph(f"<b>{escape(lbl['neutral'])}</b>", body_style),
        ]]
        for a in aspects[:12]:
            a_data.append([
                _p(a.get("aspect", ""), body_style),
                _p(str(a.get("total", 0)), body_style),
                _p(f"{a.get('positive', 0)} ({a.get('positive_pct', 0)}%)", body_style),
                _p(f"{a.get('negative', 0)} ({a.get('negative_pct', 0)}%)", body_style),
                _p(f"{a.get('neutral', 0)} ({a.get('neutral_pct', 0)}%)", body_style),
            ])
        atbl = Table(a_data, colWidths=[2.2 * inch, 0.75 * inch, 1.25 * inch, 1.25 * inch, 1.25 * inch])
        atbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LAVENDER),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PURPLE_LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.4, LAVENDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(atbl)
    else:
        story.append(_p(lbl["none_aspects"], body_style))

    # 4. Recurring Complaints — Bullet Points (deduplicated)
    story.append(_p(f"4. {lbl['sec_complaints']}", h2_style))
    if complaints:
        for c in complaints:
            story.append(
                Paragraph(
                    f"• <b>{escape(str(c.get('title', 'Complaint')))}</b> "
                    f"[{escape(str(c.get('severity', 'medium')).upper())}, {c.get('affected_count', 0)}]: "
                    f"{escape(str(c.get('description', '')))}",
                    body_style,
                )
            )
    else:
        story.append(_p(lbl["none_complaints"], body_style))

    # 5. Frequency Bar Chart — Theme Analysis
    story.append(_p(f"5. {lbl['sec_complaint_chart']}", h2_style))
    story.append(_theme_bar_drawing(analysis.theme_results or [], body_font))

    # 6. Highlights — Bullet Points
    story.append(_p(f"6. {lbl['sec_highlights']}", h2_style))
    if highlights:
        for h in highlights:
            story.append(
                Paragraph(
                    f"• <b>{escape(str(h.get('title', 'Highlight')))}</b> ({h.get('positive_count', 0)}): "
                    f"{escape(str(h.get('description', '')))}",
                    body_style,
                )
            )
    else:
        story.append(_p(lbl["none_highlights"], body_style))

    # 7. Participant Suggestions — Bullet Points
    story.append(_p(f"7. {lbl['sec_suggestions']}", h2_style))
    if suggestions:
        for s in suggestions:
            story.append(
                Paragraph(
                    f"• <b>{escape(str(s.get('category', 'Suggestion')))}</b> ({s.get('frequency', 0)}x): "
                    f"{escape(str(s.get('summary', '')))}",
                    body_style,
                )
            )
    else:
        story.append(_p(lbl["none_suggestions"], body_style))

    # 8. AI-Recommended Suggestions — Bullet Points
    story.append(_p(f"8. {lbl['sec_ai_recs']}", h2_style))
    if recs:
        for r in recs:
            story.append(
                Paragraph(
                    f"• <b>[{escape(str(r.get('priority', 'medium')).upper())}] {escape(str(r.get('title', '')))}</b>: "
                    f"{escape(str(r.get('explanation', '')))} — {escape(str(r.get('suggested_action', '')))}",
                    body_style,
                )
            )
    else:
        story.append(_p(lbl["none_recs"], body_style))

    # 9. Original Participant Responses Table (BEFORE Conclusion — columns matching UI)
    story.append(_p(f"9. {lbl['sec_responses']} ({total_valid})", h2_style))
    if sample_feedback:
        tbl_hdr_style = ParagraphStyle(
            "ZyraTblHdr",
            parent=body_style,
            fontName=bold_font,
            fontSize=8.5,
            leading=11,
            textColor=colors.white,
        )
        tbl_cell_style = ParagraphStyle(
            "ZyraTblCell",
            parent=body_style,
            fontName=body_font,
            fontSize=8.0,
            leading=10.5,
            textColor=TEXT_DARK,
            spaceAfter=0,
        )
        resp_rows = [[
            Paragraph("<b>Sentiment</b>", tbl_hdr_style),
            Paragraph("<b>Theme</b>", tbl_hdr_style),
            Paragraph("<b>Lang</b>", tbl_hdr_style),
            Paragraph("<b>Original Feedback</b>", tbl_hdr_style),
            Paragraph("<b>Aspects</b>", tbl_hdr_style),
        ]]
        for fb in sample_feedback[:250]:
            s_lbl = str(getattr(fb, "overall_sentiment", None) or "neutral").capitalize()
            theme_lbl = str(getattr(fb, "assigned_theme", None) or "—")
            lang_lbl = str(getattr(fb, "language", None) or "en").upper()
            orig_txt = str(getattr(fb, "original_response", "") or "")
            raw_aspects = getattr(fb, "aspect_sentiments", None) or []
            asp_str = ", ".join(
                f"{a.get('aspect', '')}: {a.get('sentiment', '')}"
                for a in raw_aspects
                if isinstance(a, dict) and a.get("aspect")
            ) or "—"
            resp_rows.append([
                Paragraph(escape(s_lbl), tbl_cell_style),
                Paragraph(escape(theme_lbl), tbl_cell_style),
                Paragraph(escape(lang_lbl), tbl_cell_style),
                Paragraph(escape(orig_txt[:350]), tbl_cell_style),
                Paragraph(escape(asp_str[:160]), tbl_cell_style),
            ])
        resp_tbl = Table(
            resp_rows,
            colWidths=[0.85 * inch, 1.25 * inch, 0.5 * inch, 2.75 * inch, 1.5 * inch],
            repeatRows=1,
        )
        resp_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PURPLE_DARK),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PURPLE_LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.35, LAVENDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(resp_tbl)
        if total_valid > len(sample_feedback[:250]):
            story.append(Spacer(1, 4))
            story.append(
                _p(
                    f"Showing first {len(sample_feedback[:250])} responses in table out of {total_valid} total analyzed responses.",
                    body_style,
                )
            )
    else:
        story.append(_p(lbl["none_responses"], body_style))

    # 10. Conclusion — Overall Workshop Performance (Strengths, Weaknesses, Improvements — STRICTLY LAST)
    story.append(_p(f"10. {lbl['sec_conclusion']}", h2_style))
    conclusion_text = sent.get("conclusion") or analysis.overall_summary or "Workshop feedback analysis completed."
    story.append(_p(conclusion_text, body_style))
    for key, heading in [
        ("strengths", lbl["strengths"]),
        ("weaknesses", lbl["weaknesses"]),
        ("improvements", lbl["improvements"]),
    ]:
        items = sent.get(key) or []
        if items:
            story.append(Paragraph(f"<b>{escape(heading)}:</b>", body_style))
            for item in items:
                story.append(Paragraph(f"• {escape(str(item))}", body_style))

    doc.build(story)
    return output_path


def generate_comparison_pdf(
    output_path: Path,
    comparison: Any,
    language: str = "en",
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    body_font, bold_font = _register_fonts()
    lbl = _lbl(language)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    h2_style = ParagraphStyle(
        "ZyraCmpH2", parent=styles["Heading2"], fontName=bold_font, fontSize=12.5, textColor=PURPLE_PRIMARY, spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "ZyraCmpBody", parent=styles["BodyText"], fontName=body_font, fontSize=9.5, leading=13.5, textColor=TEXT_DARK, spaceAfter=5
    )

    res = comparison.comparison_results or {}
    series = res.get("series", [])
    motive = getattr(comparison, "motive", None) or res.get("motive", "")

    story: List[Any] = []
    story.append(_zyra_logo_header(f"{lbl['cmp_title']} — {comparison.title}", bold_font, body_font))
    story.append(Spacer(1, 8))

    if motive:
        story.append(_p(f"1. {lbl['cmp_motive']}", h2_style))
        story.append(_p(motive, body_style))

    story.append(_p(f"2. {lbl['cmp_summary']}", h2_style))
    story.append(_p(res.get("written_summary") or "Comparison completed.", body_style))

    if series:
        d = Drawing(460, 175)
        bc = VerticalBarChart()
        bc.x = 45
        bc.y = 30
        bc.height = 120
        bc.width = 380
        bc.data = [
            [s.get("positive_pct", 0) for s in series],
            [s.get("negative_pct", 0) for s in series],
            [s.get("neutral_pct", 0) for s in series],
        ]
        bc.categoryAxis.categoryNames = [str(s.get("label", ""))[:18] for s in series]
        bc.categoryAxis.labels.fontName = body_font
        bc.categoryAxis.labels.fontSize = 8
        bc.valueAxis.valueMin = 0
        bc.valueAxis.valueMax = 100
        bc.bars[0].fillColor = GREEN
        bc.bars[1].fillColor = RED
        bc.bars[2].fillColor = GRAY
        d.add(bc)
        story.append(_p(f"3. {lbl['cmp_chart']}", h2_style))
        story.append(d)

        tbl_data = [["Dataset / Cohort", "Sample Size", "Positive %", "Negative %", "Neutral %", "Complaint Rate %"]]
        for s in series:
            tbl_data.append(
                [
                    _p(s.get("label", ""), body_style),
                    str(s.get("sample_size", 0)),
                    f"{s.get('positive_pct', 0)}%",
                    f"{s.get('negative_pct', 0)}%",
                    f"{s.get('neutral_pct', 0)}%",
                    f"{s.get('complaint_rate_pct', 0)}%",
                ]
            )
        tbl = Table(tbl_data, colWidths=[1.9 * inch, 0.85 * inch, 0.85 * inch, 0.85 * inch, 0.85 * inch, 1.0 * inch])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PURPLE_DARK),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, -1), body_font),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PURPLE_LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.4, LAVENDER),
                ]
            )
        )
        story.append(tbl)

    story.append(_p(f"4. {lbl['cmp_improvements']}", h2_style))
    for imp in res.get("improvements", []):
        story.append(_p(f"• {imp}", body_style))

    story.append(_p(f"5. {lbl['cmp_declines']}", h2_style))
    for dec in res.get("declines", []):
        story.append(_p(f"• {dec}", body_style))
    for iss in res.get("remaining_issues", []):
        story.append(_p(f"• {iss}", body_style))

    if res.get("meaningful_differences"):
        story.append(_p(f"6. {lbl['cmp_differences']}", h2_style))
        for diff in res.get("meaningful_differences", []):
            story.append(_p(f"• {diff}", body_style))

    story.append(_p(f"7. {lbl['cmp_recs']}", h2_style))
    for r in res.get("recommendations", []):
        story.append(
            Paragraph(
                f"• <b>[{escape(str(r.get('priority', 'medium')).upper())}] {escape(str(r.get('title', '')))}</b>: "
                f"{escape(str(r.get('rationale', '')))} — {escape(str(r.get('suggested_action', '')))}",
                body_style,
            )
        )

    # Absolute final section: Conclusion
    story.append(_p(f"8. {lbl['cmp_conclusion']}", h2_style))
    story.append(_p(res.get("conclusion") or res.get("written_summary") or "Comparison completed.", body_style))

    doc.build(story)
    return output_path
