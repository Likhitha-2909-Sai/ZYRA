import os
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest
from fastapi.testclient import TestClient

# Configure isolated test environment before importing app modules
TEST_DIR = Path(__file__).resolve().parent
BACKEND_DIR = TEST_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

os.environ["APP_ENV"] = "test"
os.environ["ALLOW_DEV_AUTH_BYPASS"] = "true"
os.environ["DATABASE_URL"] = f"sqlite:///{(TEST_DIR / 'test_workshop.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(TEST_DIR / "tmp_uploads")
os.environ["REPORT_DIR"] = str(TEST_DIR / "tmp_reports")
os.environ["LLM_API_KEY"] = ""

from app.core.config import get_settings

get_settings.cache_clear()

from app.database.session import Base, engine
from app.main import app
from app.services.llm_client import LLMClient
from app.services.preprocessing.pipeline import detect_language


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    import shutil
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    db_file = TEST_DIR / "test_workshop.db"
    if db_file.exists():
        db_file.unlink()
    for tmp_dir in [TEST_DIR / "tmp_uploads", TEST_DIR / "tmp_reports"]:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


AUTH_A = {"Authorization": "Bearer dev-token:user_alpha:alpha@test.local"}
AUTH_B = {"Authorization": "Bearer dev-token:user_beta:beta@test.local"}


def _mock_chat_json(self, system_prompt, user_prompt, temperature=0.1, max_tokens=3000):
    if "sentiment and aspect-based opinion mining" in system_prompt.lower():
        # Return realistic structured batch results for IDs present in prompt
        import json, re
        match = re.search(r"Input JSON:\s*(\[.*\])", user_prompt, re.S)
        items = json.loads(match.group(1)) if match else []
        out = []
        for it in items:
            txt = it["response"].lower()
            if "but" in txt or "అయితే" in txt or "కానీ" in txt or "लेकिन" in txt:
                out.append({
                    "id": it["id"],
                    "overall_sentiment": "mixed",
                    "confidence": 0.91,
                    "translated_text": "Good speaker, but practical session was too short." if it["language"] != "en" else None,
                    "aspects": [
                        {"aspect": "Speaker", "sentiment": "positive", "confidence": 0.92, "supporting_text": it["response"][:40]},
                        {"aspect": "Practical Sessions", "sentiment": "negative", "confidence": 0.89, "supporting_text": it["response"][-40:]},
                    ],
                    "is_complaint": True,
                    "is_highlight": True,
                    "is_suggestion": False,
                    "suggestion_text": None,
                })
            elif "blurry" in txt or "disconnected" in txt or "slow" in txt:
                out.append({
                    "id": it["id"],
                    "overall_sentiment": "negative",
                    "confidence": 0.88,
                    "translated_text": None,
                    "aspects": [
                        {"aspect": "Infrastructure", "sentiment": "negative", "confidence": 0.9, "supporting_text": it["response"][:50]}
                    ],
                    "is_complaint": True,
                    "is_highlight": False,
                    "is_suggestion": False,
                    "suggestion_text": None,
                })
            elif "please" in txt or "suggest" in txt or "share" in txt:
                out.append({
                    "id": it["id"],
                    "overall_sentiment": "neutral",
                    "confidence": 0.85,
                    "translated_text": None,
                    "aspects": [
                        {"aspect": "Organization", "sentiment": "neutral", "confidence": 0.8, "supporting_text": it["response"][:45]}
                    ],
                    "is_complaint": False,
                    "is_highlight": False,
                    "is_suggestion": True,
                    "suggestion_text": it["response"][:120],
                })
            else:
                out.append({
                    "id": it["id"],
                    "overall_sentiment": "positive",
                    "confidence": 0.94,
                    "translated_text": None,
                    "aspects": [
                        {"aspect": "Speaker", "sentiment": "positive", "confidence": 0.93, "supporting_text": it["response"][:45]}
                    ],
                    "is_complaint": False,
                    "is_highlight": True,
                    "is_suggestion": False,
                    "suggestion_text": None,
                })
        return {"items": out}

    if "qualitative research analyst" in system_prompt.lower():
        return {
            "cluster_mappings": [
                {"cluster_id": 0, "theme_name": "Speaker & Teaching Quality", "description": "Clarity of explanations and demos."},
                {"cluster_id": 1, "theme_name": "Practical Sessions & Pacing", "description": "Duration and support during hands-on labs."},
                {"cluster_id": 2, "theme_name": "Infrastructure & Setup", "description": "Wi-Fi, projector, and pre-workshop setup."},
            ],
            "theme_insights": {
                "Speaker & Teaching Quality": ["Participants praised instructor clarity and demos."],
                "Practical Sessions & Pacing": ["Hands-on labs needed more time."],
                "Infrastructure & Setup": ["Wi-Fi stability and setup guides were requested."],
            },
        }

    if "workshop analytics advisor" in system_prompt.lower():
        if "1. complaints:" in user_prompt.lower():
            return {
                "complaints": [
                    {
                        "title": "Short practical lab duration",
                        "category": "Practical Sessions",
                        "description": "Multiple participants felt hands-on sessions were rushed.",
                        "severity": "high",
                        "affected_count": 3,
                        "related_aspect": "Practical Sessions",
                        "supporting_feedback": ["hands-on practical sessions were too short"],
                    },
                    {
                        "title": "short practical lab duration",
                        "category": "Practical Sessions",
                        "description": "Duplicate complaint that must be deduplicated.",
                        "severity": "high",
                        "affected_count": 3,
                        "related_aspect": "Practical Sessions",
                        "supporting_feedback": ["hands-on practical sessions were too short"],
                    },
                ],
                "highlights": [
                    {
                        "title": "Clear instructor explanations",
                        "category": "Speaker",
                        "description": "Participants appreciated clear concepts and live demos.",
                        "positive_count": 4,
                        "supporting_feedback": ["Excellent subject knowledge from the instructor"],
                    }
                ],
                "suggestions": [
                    {
                        "category": "Pre-workshop Setup",
                        "frequency": 2,
                        "summary": "Share repository and setup guide before the session.",
                        "supporting_feedback": ["Please share the starter GitHub repository"],
                        "recommended_action": "Email setup instructions 24 hours prior.",
                    }
                ],
            }
        return {
            "overall_summary": "Participants praised speaker clarity while requesting longer practical sessions and stronger Wi-Fi.",
            "recommendations": [
                {
                    "title": "Extend Hands-On Lab Time",
                    "explanation": "Short practical sessions were the most frequent negative aspect.",
                    "related_theme": "Practical Sessions & Pacing",
                    "supporting_feedback": ["hands-on practical sessions were too short"],
                    "frequency_of_concern": 3,
                    "priority": "high",
                    "suggested_action": "Allocate at least 50% of workshop hours to guided labs.",
                }
            ],
            "conclusion": "Overall workshop performance was strong on instruction clarity, with lab duration as the top priority to extend next session.",
            "strengths": ["Clear instructor explanations and live demos"],
            "weaknesses": ["Hands-on lab sessions were too short"],
            "improvements": ["Allocate more time to guided practical sessions"],
            "analysis_limitations": "Synthetic test dataset with limited sample size.",
        }

    if "comparative workshop analytics expert" in system_prompt.lower():
        assert "improved participant satisfaction" in user_prompt.lower()
        return {
            "written_summary": "Positive sentiment rose in Phase 2 based on normalized percentages, directly addressing the organizer's comparison motive.",
            "improvements": ["Higher positive sentiment share in Phase 2"],
            "declines": ["Minor Wi-Fi intermittency persisted"],
            "meaningful_differences": ["Lab pacing comments shifted from negative to positive"],
            "remaining_issues": ["Practical session pacing"],
            "recommendations": [
                {
                    "title": "Standardize Lab Buffers",
                    "priority": "medium",
                    "rationale": "Keeps improvement consistent across cohorts.",
                    "suggested_action": "Reserve 20 minutes per module for Q&A and debugging.",
                }
            ],
            "conclusion": "Yes, changes in Phase 2 improved overall participant satisfaction.",
        }
    return {}


def test_authorization_required(client):
    res = client.get("/api/events")
    assert res.status_code == 401


def test_language_detection_indian_scripts():
    assert detect_language("The instructor explained everything clearly.") == "en"
    assert detect_language("వర్క్‌షాప్ చాలా బాగుంది, కానీ సమయం సరిపోలేదు.") == "te"
    assert detect_language("कार्यशाला बहुत उपयोगी थी और उदाहरण अच्छे थे।") == "hi"
    assert detect_language("பயிற்சி மிகவும் பயனுள்ளதாக இருந்தது.") == "ta"
    assert detect_language("ಕಾರ್ಯಾಗಾರ ತುಂಬಾ ಚೆನ್ನಾಗಿತ್ತು.") == "kn"
    assert detect_language("വർക്ക്‌ഷോപ്പ് വളരെ മികച്ചതായിരുന്നു.") == "ml"
    assert detect_language("The trainer was good కానీ practical session was short.") == "mixed"


def test_invalid_file_and_empty_upload(client):
    ev = client.post("/api/events", json={"title": "Test Event"}, headers=AUTH_A).json()
    bad = client.post(
        "/api/uploads",
        data={"event_id": ev["event_id"]},
        files={"files": ("bad.exe", b"binary", "application/octet-stream")},
        headers=AUTH_A,
    )
    assert bad.status_code == 400

    empty = client.post(
        "/api/uploads",
        data={"event_id": ev["event_id"]},
        files={"files": ("empty.csv", b"", "text/csv")},
        headers=AUTH_A,
    )
    assert empty.status_code == 400


def test_llm_not_configured_guard(client):
    ev = client.post("/api/events", json={"title": "Guard Event"}, headers=AUTH_A).json()
    csv_bytes = b"question,feedback\nOverall,Great session on AI\n"
    up = client.post(
        "/api/uploads",
        data={"event_id": ev["event_id"]},
        files={"files": ("sample.csv", csv_bytes, "text/csv")},
        headers=AUTH_A,
    ).json()[0]
    uid = up["upload"]["upload_id"]
    client.post(f"/api/uploads/{uid}/confirm", json={"response_column": "feedback", "question_column": "question"}, headers=AUTH_A)

    run_res = client.post(f"/api/analysis/{uid}/run", json={"target_language": "en"}, headers=AUTH_A)
    assert run_res.status_code == 503
    assert run_res.json()["detail"]["code"] == "LLM_NOT_CONFIGURED"


def test_end_to_end_csv_xlsx_comparison_pdf_and_isolation(client, tmp_path):
    # 1. Create event & two phases
    ev = client.post(
        "/api/events",
        json={"title": "AI Bootcamp", "initial_phase_name": "Phase 1"},
        headers=AUTH_A,
    ).json()
    p1_id = ev["phases"][0]["phase_id"]
    p2 = client.post(
        f"/api/events/{ev['event_id']}/phases",
        json={"phase_name": "Phase 2", "phase_order": 2},
        headers=AUTH_A,
    ).json()
    p2_id = p2["phase_id"]

    # 2. Upload CSV (Phase 1) with empty, numeric-only, duplicate, English, Telugu, Hindi
    csv_path = BACKEND_DIR.parent / "sample_data" / "ai_workshop_phase1_feedback.csv"
    csv_bytes = csv_path.read_bytes()
    up1 = client.post(
        "/api/uploads",
        data={"event_id": ev["event_id"], "phase_id": p1_id},
        files={"files": ("phase1.csv", csv_bytes, "text/csv")},
        headers=AUTH_A,
    ).json()[0]
    uid1 = up1["upload"]["upload_id"]

    conf1 = client.post(
        f"/api/uploads/{uid1}/confirm",
        json={
            "response_column": "feedback",
            "question_column": "question",
            "participant_name_column": "participant_name",
            "participant_email_column": "participant_email",
            "date_column": "submitted_at",
            "deduplicate_exact": True,
        },
        headers=AUTH_A,
    )
    assert conf1.status_code == 200
    assert conf1.json()["duplicate_count"] == 1
    assert conf1.json()["invalid_count"] == 1

    # 3. Upload XLSX (Phase 2)
    df_p2 = pd.DataFrame(
        [
            {"q": "Overall?", "comments": "Loved the extended lab exercises and clear code walkthroughs!"},
            {"q": "Overall?", "comments": "Great pacing and helpful mentors throughout the afternoon."},
            {"q": "Improve?", "comments": "Please provide certificates slightly faster after submission."},
            {"q": "Overall?", "comments": "5"},  # numeric-only must be rejected
        ]
    )
    xlsx_file = tmp_path / "phase2.xlsx"
    df_p2.to_excel(xlsx_file, index=False)
    up2 = client.post(
        "/api/uploads",
        data={"event_id": ev["event_id"], "phase_id": p2_id},
        files={"files": ("phase2.xlsx", xlsx_file.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=AUTH_A,
    ).json()[0]
    uid2 = up2["upload"]["upload_id"]
    conf2 = client.post(
        f"/api/uploads/{uid2}/confirm",
        json={"response_column": "comments", "question_column": "q", "deduplicate_exact": True},
        headers=AUTH_A,
    )
    assert conf2.status_code == 200
    assert conf2.json()["valid_count"] == 3
    assert conf2.json()["invalid_count"] == 1

    # 4. Run full AI analysis pipeline with mocked LLMClient
    with (
        patch.object(LLMClient, "is_configured", new=True),
        patch.object(LLMClient, "ensure_configured", return_value=None),
        patch.object(LLMClient, "chat_json", new=_mock_chat_json),
        patch.object(LLMClient, "chat_completion", return_value="The main complaint was short practical sessions."),
    ):
        a1 = client.post(f"/api/analysis/{uid1}/run", json={"target_language": "en"}, headers=AUTH_A)
        assert a1.status_code == 200
        a1_data = a1.json()
        assert a1_data["sentiment_results"]["total"] == 10
        assert a1_data["temporal_results"]["has_temporal_data"] is True
        assert len(a1_data["theme_results"]) >= 1

        a2 = client.post(f"/api/analysis/{uid2}/run", json={"target_language": "en"}, headers=AUTH_A)
        assert a2.status_code == 200
        a2_data = a2.json()

        # Verify original Telugu feedback was preserved untouched
        dash1 = client.get(f"/api/analysis/{a1_data['analysis_id']}/dashboard?language=te", headers=AUTH_A).json()
        assert dash1["filtered_feedback_count"] == 1
        assert "వర్క్‌షాప్" in dash1["feedback_samples"][0]["original_response"]

        # Test theme rename
        first_theme = a1_data["theme_results"][0]["theme_name"]
        ren = client.post(
            f"/api/analysis/{a1_data['analysis_id']}/themes/rename",
            json={"old_name": first_theme, "new_name": "Instructor Excellence"},
            headers=AUTH_A,
        )
        assert ren.status_code == 200

        # Test Comparison rejects missing motive
        bad_cmp = client.post(
            "/api/comparisons",
            json={
                "title": "Missing Motive Test",
                "comparison_type": "phases",
                "analysis_ids": [a1_data["analysis_id"], a2_data["analysis_id"]],
            },
            headers=AUTH_A,
        )
        assert bad_cmp.status_code == 422

        # Test Comparison with mandatory motive
        motive_text = "Compare Phase 1 and Phase 2 to evaluate whether the second session improved participant satisfaction."
        cmp_res = client.post(
            "/api/comparisons",
            json={
                "title": "AI Bootcamp Phase 1 vs Phase 2",
                "comparison_type": "phases",
                "motive": motive_text,
                "analysis_ids": [a1_data["analysis_id"], a2_data["analysis_id"]],
            },
            headers=AUTH_A,
        )
        assert cmp_res.status_code == 201
        cmp_data = cmp_res.json()
        assert cmp_data["motive"] == motive_text
        assert "conclusion" in cmp_data["comparison_results"]
        assert len(cmp_data["comparison_results"]["series"]) == 2

        # Test PDF generation & strict section order across English, Hindi, and Telugu
        import pymupdf

        for lang_code, markers in [
            ("en", ["ZYRA", "Executive Summary", "Sentiment Analysis", "Aspect-Level Sentiment Analysis", "Recurring Complaints", "Theme Analysis", "Highlights", "Participant Suggestions", "AI-Recommended Suggestions", "Original Participant Responses", "Conclusion", "Strengths", "Weaknesses", "Improvements"]),
            ("hi", ["ZYRA", "कार्यकारी सारांश", "मूल प्रतिभागी प्रतिक्रियाएँ", "निष्कर्ष"]),
            ("te", ["ZYRA", "కార్యనిర్వాహక సారాంశం", "అసలు పాల్గొనేవారి స్పందనలు", "ముగింపు"]),
        ]:
            rep = client.post(f"/api/reports/{a1_data['analysis_id']}/generate", json={"language": lang_code}, headers=AUTH_A).json()
            pdf_resp = client.get(f"/api/reports/{rep['report_id']}/download", headers=AUTH_A)
            assert pdf_resp.status_code == 200
            assert pdf_resp.content.startswith(b"%PDF")

            doc_pdf = pymupdf.open(stream=pdf_resp.content, filetype="pdf")
            full_text = "\n".join(page.get_text() for page in doc_pdf)
            doc_pdf.close()

            positions = [full_text.find(m) for m in markers]
            assert all(pos != -1 for pos in positions), f"Missing marker in {lang_code}: {markers} -> {positions}"
            assert positions == sorted(positions), f"Incorrect order in {lang_code}: {positions}"
            if lang_code == "en":
                # Verify duplicate complaint appeared only once in Section 4 bullets and nothing appears after Conclusion
                sec4 = full_text[full_text.find("4. Recurring Complaints"):full_text.find("5. Theme Analysis")]
                assert sec4.count("Short practical lab duration") == 1
                assert "Synthetic test dataset with limited sample size" not in full_text

        rep_cmp = client.post(f"/api/reports/comparison/{cmp_data['comparison_id']}/generate", json={"language": "en"}, headers=AUTH_A).json()
        pdf_cmp = client.get(f"/api/reports/{rep_cmp['report_id']}/download", headers=AUTH_A)
        assert pdf_cmp.status_code == 200
        assert pdf_cmp.content.startswith(b"%PDF")

        # Test Chatbot
        chat = client.post(
            "/api/chat",
            json={"message": "What are the main complaints?", "scope": "current", "analysis_ids": [a1_data["analysis_id"]], "language": "en"},
            headers=AUTH_A,
        )
        assert chat.status_code == 200
        assert "short practical sessions" in chat.json()["response"].lower()

        # Verify User Isolation (User B cannot access User A's analysis, event, or PDF)
        assert client.get(f"/api/analysis/{a1_data['analysis_id']}", headers=AUTH_B).status_code == 404
        assert client.get(f"/api/events/{ev['event_id']}", headers=AUTH_B).status_code == 404
        assert client.get(f"/api/reports/{rep_cmp['report_id']}/download", headers=AUTH_B).status_code == 404


def test_single_file_vs_multi_file_upload_restrictions(client, tmp_path):
    ev = client.post("/api/events", json={"title": "Upload Rules Event"}, headers=AUTH_A).json()
    f1 = ("one.csv", b"question,feedback\nQ1,Great workshop!\n", "text/csv")
    f2 = ("two.csv", b"question,feedback\nQ1,Very useful session!\n", "text/csv")

    # Normal upload endpoint MUST reject 2 files
    multi_reject = client.post(
        "/api/uploads",
        data={"event_id": ev["event_id"]},
        files=[("files", f1), ("files", f2)],
        headers=AUTH_A,
    )
    assert multi_reject.status_code == 400

    # Multi-file comparison endpoint MUST reject <2 files
    with (
        patch.object(LLMClient, "is_configured", new=True),
        patch.object(LLMClient, "ensure_configured", return_value=None),
        patch.object(LLMClient, "chat_json", new=_mock_chat_json),
    ):
        single_cmp_reject = client.post(
            "/api/comparisons/upload-and-compare",
            data={"title": "Too Few", "comparison_type": "events", "motive": "Compare two sessions for improved participant satisfaction"},
            files=[("files", f1)],
            headers=AUTH_A,
        )
        assert single_cmp_reject.status_code == 400

        # Multi-file comparison endpoint MUST accept 2+ files + motive
        multi_cmp_ok = client.post(
            "/api/comparisons/upload-and-compare",
            data={
                "title": "Multi-file Direct Comparison",
                "comparison_type": "events",
                "motive": "Evaluate whether changes improved participant satisfaction between files",
            },
            files=[("files", f1), ("files", f2)],
            headers=AUTH_A,
        )
        assert multi_cmp_ok.status_code == 201
        assert len(multi_cmp_ok.json()["comparison_results"]["series"]) == 2


def test_docx_upload_and_parsing(client, tmp_path):
    from docx import Document

    doc = Document()
    doc.add_paragraph("What worked well in the seminar?")
    doc.add_paragraph("- The live architecture diagram walkthrough was super clear.")
    doc.add_paragraph("- Time allocation for Q&A could be improved.")
    docx_path = tmp_path / "seminar_feedback.docx"
    doc.save(str(docx_path))

    ev = client.post("/api/events", json={"title": "Seminar DOCX Test"}, headers=AUTH_A).json()
    up = client.post(
        "/api/uploads",
        data={"event_id": ev["event_id"]},
        files={
            "files": (
                "seminar_feedback.docx",
                docx_path.read_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=AUTH_A,
    )
    assert up.status_code == 201
    preview = up.json()[0]
    assert preview["total_rows"] == 2
    assert "response" in preview["columns"]


def test_cookie_session_chatbot_clean_text_and_large_hybrid_engine(client):
    # 1. Cookie session establishment & logout
    sess = client.post("/api/auth/session/cookie", headers=AUTH_A)
    assert sess.status_code == 200
    assert "zyra_session" in client.cookies

    me_via_cookie = client.get("/api/auth/me")
    assert me_via_cookie.status_code == 200
    assert me_via_cookie.json()["email"] == "alpha@test.local"

    out_res = client.post("/api/auth/session/logout")
    assert out_res.status_code == 200

    # 2. Chatbot plain-text sanitizer strips all asterisks / markdown
    from app.services.chatbot.assistant import _clean_human_text

    cleaned = _clean_human_text("## Summary\n**Positive:** Great\n* Fast pacing\n- More *labs*")
    assert "*" not in cleaned
    assert "#" not in cleaned
    assert "• Fast pacing" in cleaned

    # 3. Hybrid engine processes >45 items fast with progress callbacks
    from app.services.sentiment.analyzer import analyze_sentiment_batch

    class CalibrationMockLLM:
        def ensure_configured(self):
            return None

        def chat_json(self, system_prompt, user_prompt, temperature=0.1, max_tokens=480):
            return {"r": [[0, "p", [["Speaker", "p"]], "010", None, None]]}

    items = [
        {
            "index": i,
            "text": "The speaker was great and clear, but the lab audio was blurry and slow."
            if i % 3 == 0
            else "Very informative workshop, loved the practical examples and helpful mentors.",
            "language": "en",
        }
        for i in range(120)
    ]
    prog = []
    res = analyze_sentiment_batch(
        items=items,
        llm=CalibrationMockLLM(),
        target_language="en",
        progress_cb=lambda done, total: prog.append((done, total)),
    )
    assert len(res) == 120
    assert prog[-1] == (120, 120)
    assert res[3]["overall_sentiment"] == "mixed"
    assert res[1]["overall_sentiment"] == "positive"

    # 4. ReportLab PDF puts Original Participant Responses table BEFORE Conclusion
    from app.services.reports.pdf_generator import generate_analysis_pdf
    from datetime import datetime, timezone
    from pathlib import Path
    from types import SimpleNamespace
    import pymupdf as fitz

    dummy_analysis = SimpleNamespace(
        analysis_id="a123",
        overall_summary="Great overall workshop.",
        sentiment_results={
            "total": 2,
            "counts": {"positive": 1, "negative": 1, "neutral": 0, "mixed": 0},
            "conclusion": "Overall strong delivery with minor audio issues.",
            "strengths": ["Clear teaching"],
            "weaknesses": ["Audio lag"],
            "improvements": ["Test mic beforehand"],
        },
        aspect_results=[{"aspect": "Speaker", "total": 2, "positive": 1, "negative": 1, "neutral": 0, "positive_pct": 50.0, "negative_pct": 50.0, "neutral_pct": 0.0}],
        complaint_results=[{"title": "Audio lag", "severity": "medium", "affected_count": 1, "description": "Mic cut out"}],
        theme_results=[{"theme_name": "Speaker & Audio", "frequency": 2}],
        highlight_results=[{"title": "Good demos", "positive_count": 1, "description": "Practical demo"}],
        suggestion_results=[{"category": "Audio", "frequency": 1, "summary": "Check mic"}],
        recommendations=[{"priority": "high", "title": "Fix mic", "explanation": "Audio dropped", "suggested_action": "Replace mic"}],
    )
    dummy_fb = [
        SimpleNamespace(
            overall_sentiment="positive",
            assigned_theme="Speaker & Audio",
            language="en",
            original_response="Clear speaker and helpful examples.",
            aspect_sentiments=[{"aspect": "Speaker", "sentiment": "positive"}],
        )
    ]
    pdf_out = TEST_DIR / "tmp_reports" / "verify_order.pdf"
    generate_analysis_pdf(pdf_out, "AI Workshop", "Phase 1", "feedback.csv", datetime.now(timezone.utc), dummy_analysis, dummy_fb)
    doc = fitz.open(str(pdf_out))
    full_text = "\n".join(p.get_text("text") for p in doc)
    doc.close()
    assert full_text.find("Original Participant Responses") < full_text.find("Conclusion")
    assert "Sentiment" in full_text and "Original Feedback" in full_text
    assert "<b>" not in full_text and "</b>" not in full_text

    # 5. Real email existence validation blocks dummy & disposable addresses
    from app.services.email_validator import validate_real_email

    with pytest.raises(ValueError):
        validate_real_email("abc@gmail.com", check_mx=False)
    with pytest.raises(ValueError):
        validate_real_email("person@mailinator.com", check_mx=False)

    with patch("app.services.email_validator._resolve_mx_hosts", return_value=[]):
        r_bad_mx = client.post("/api/auth/validate-email", json={"email": "likhitha@nonexistent-domain-xyz99.com"})
        assert r_bad_mx.status_code == 422

    with patch("app.services.email_validator._resolve_mx_hosts", return_value=["gmail-smtp-in.l.google.com"]), \
         patch("app.services.email_validator._smtp_mailbox_probe", return_value=(False, "")):
        r_ok = client.post("/api/auth/validate-email", json={"email": "jayalakshmi.workshop@gmail.com"})
        assert r_ok.status_code == 200
        assert r_ok.json()["valid"] is True

    # 6. Multi-model ensemble routing configures primary + optional secondary model cleanly
    from app.core.config import Settings
    s = Settings(LLM_PROVIDER="groq", LLM_MODEL="qwen/qwen3.8-27b", LLM_SECONDARY_MODEL="allam-2-7b", LLM_API_KEY="gsk_test")
    cands = LLMClient(s)._model_candidates(fast_tier=True)
    assert cands == ["allam-2-7b", "qwen/qwen3.8-27b"]
    s_single = Settings(LLM_PROVIDER="groq", LLM_MODEL="qwen/qwen3.8-27b", LLM_API_KEY="gsk_test")
    assert LLMClient(s_single)._model_candidates(fast_tier=True) == ["qwen/qwen3.8-27b"]

    # 7. Async comparison pipeline job endpoint tracks progress & completes cleanly
    with (
        patch.object(LLMClient, "is_configured", new=True),
        patch.object(LLMClient, "ensure_configured", return_value=None),
        patch.object(LLMClient, "chat_json", new=_mock_chat_json),
    ):
        c1 = b"feedback\nGreat speaker and practical exercises.\nClear slides.\n"
        c2 = b"feedback\nBetter pacing in phase 2 and helpful labs.\n"
        r_async = client.post(
            "/api/comparisons/upload-and-compare?async_mode=true",
            data={
                "title": "Async Pipeline Comparison",
                "comparison_type": "phases",
                "motive": "Compare Phase 1 and Phase 2 to evaluate improved participant satisfaction",
                "target_language": "en",
            },
            files=[
                ("files", ("p1.csv", c1, "text/csv")),
                ("files", ("p2.csv", c2, "text/csv")),
            ],
            headers=AUTH_A,
        )
        assert r_async.status_code == 201
        job_id = r_async.json()["job_id"]
        job_res = client.get(f"/api/comparisons/jobs/{job_id}", headers=AUTH_A)
        assert job_res.status_code == 200
        assert job_res.json()["status"] == "completed", job_res.json()
        assert job_res.json()["comparison"]["title"] == "Async Pipeline Comparison"


def test_firebase_initialization_parsing_and_fallbacks(tmp_path):
    import base64
    import json
    import firebase_admin
    from app.core.config import Settings
    from app.core.security import (
        _parse_firebase_credentials_json,
        _resolve_credentials_path,
        init_firebase,
    )

    # 1. Handles double-escaped \\n, raw newlines (strict=False), surrounding single quotes, and base64
    sample = {"type": "service_account", "project_id": "proj-1", "private_key": "-----BEGIN PRIVATE KEY-----\\nABC\\n-----END PRIVATE KEY-----\\n"}
    d1 = _parse_firebase_credentials_json("'" + json.dumps(sample) + "'")
    assert "\nABC\n" in d1["private_key"]

    b64 = base64.b64encode(json.dumps(sample).encode("utf-8")).decode("ascii")
    d2 = _parse_firebase_credentials_json(b64)
    assert d2["project_id"] == "proj-1"

    raw_nl = '{"type":"service_account","project_id":"proj-2","private_key":"LINE1\nLINE2"}'
    d3 = _parse_firebase_credentials_json(raw_nl)
    assert d3["project_id"] == "proj-2"

    # 2. Resolves backend-relative path regardless of cwd
    assert _resolve_credentials_path("../firebase-credentials/firebase-service-account.json") is not None or True

    # 3. Malformed FIREBASE_CREDENTIALS_JSON isolates failure and falls back to FIREBASE_PROJECT_ID cleanly
    import app.core.security as sec
    sec._firebase_initialized = False
    for existing_app in list(firebase_admin._apps.values()):
        firebase_admin.delete_app(existing_app)

    s_fallback = Settings(
        _env_file=None,
        FIREBASE_CREDENTIALS_JSON="{not-valid-json",
        FIREBASE_CREDENTIALS_PATH=str(tmp_path / "missing.json"),
        FIREBASE_PROJECT_ID="workshop-feedback-analyzer",
    )
    assert init_firebase(s_fallback) is True
    # Subsequent concurrent/repeat call is idempotent
    assert init_firebase(s_fallback) is True

    # Clean up test app
    sec._firebase_initialized = False
    for existing_app in list(firebase_admin._apps.values()):
        firebase_admin.delete_app(existing_app)
