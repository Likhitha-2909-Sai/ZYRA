# Workshop Feedback Sentiment & Theme Analyzer

**An AI-powered, full-stack qualitative feedback analytics platform built exclusively for open-ended textual workshop, seminar, and training responses.**

---

## 1. Project Title
**Workshop Feedback Sentiment & Theme Analyzer** (UI Brand: **FeedbackPulse AI**)

## 2. Project Overview
Organizers of college workshops, technical bootcamps, faculty development programs, and corporate trainings routinely collect spreadsheets or documents containing hundreds of open-ended participant comments. **Workshop Feedback Sentiment & Theme Analyzer** transforms unstructured, multilingual participant text into interactive dashboards, aspect-level sentiment breakdowns, semantic theme clusters, ranked complaints, actionable AI recommendations, event/phase comparisons, ReportLab PDF reports, and a conversational AI + voice assistant.

> **Important Scope Restriction:** This platform is designed **exclusively for open-ended textual feedback**. It intentionally does **not** perform numeric/star rating analysis, MCQ/multiple-choice grading, or survey form collection. Only existing feedback files uploaded by organizers are analyzed.

## 3. Problem Statement
Reading hundreds of open-ended comments manually is slow, subjective, and error-prone. Standard spreadsheet tools cannot automatically separate mixed sentences (e.g., praising a speaker while criticizing lab time), group multilingual comments into coherent themes, or compare improvements fairly when Phase 1 has 120 responses and Phase 2 has 85 responses.

## 4. Objectives
- Automatically ingest and clean open-ended feedback from CSV, Excel, PDF, and DOCX files.
- Detect English and major Indian languages (Telugu, Hindi, Tamil, Kannada, Malayalam) without ever altering or overwriting original participant responses.
- Perform overall and **aspect-level** sentiment analysis (positive, negative, neutral, mixed).
- Discover recurring themes dynamically using **semantic embeddings + K-Means clustering + LLM consolidation**.
- Identify ranked complaints, highlights, participant suggestions, and grounded AI recommendations.
- Compare workshops or phases fairly using **percentage-normalized metrics** and explicit sample sizes.
- Deliver interactive Recharts dashboards, downloadable ReportLab PDF reports, a grounded AI Chatbot, and a Web Speech Voice Assistant.

## 5. Main Features
- Futuristic AI landing page (`/`), protected workspace routes, and Light/Dark mode.
- Firebase Authentication (Email/Password, Google Sign-In, Email Verification, Password Reset) with backend ID token verification.
- Multi-file drag-and-drop upload (up to 50 MB), SHA-256 duplicate file detection, data preview, and interactive column mapping.
- Preprocessing pipeline: whitespace cleanup, missing/numeric-only filtering, optional exact deduplication, and script + statistical language detection.
- Configurable OpenAI-compatible LLM integration (defaulting to **Grok / xAI**).
- Interactive Analytics Dashboard with 15+ Recharts visualizations (Donut, Pie, Bar, Stacked Bar, Treemap, Line, Area, Word Cloud, Phrase Frequency).
- Theme Explorer with expandable insights, theme renaming, and theme merging.
- Event & Phase Comparison with grouped/trajectory charts and theme prevalence heatmap.
- Downloadable ReportLab PDF reports with embedded vector charts.
- Grounded **Feedback Intelligence Assistant** chatbot + **Voice Assistant** (Speech-to-Text & Text-to-Speech).
- Full Report History, search/filtering, and user-isolated deletion.

## 6. Technology Stack
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide React, Recharts, React Router, Axios, Firebase Web SDK.
- **Backend:** Python, FastAPI, Pydantic / pydantic-settings, SQLAlchemy ORM, Pandas, OpenPyXL, PyMuPDF (`fitz`), python-docx, Scikit-Learn, NumPy, langdetect, ReportLab, HTTPX, Uvicorn.
- **Database:** SQLite (default for local development, PostgreSQL-ready via `DATABASE_URL`).
- **AI / LLM:** Configurable OpenAI-compatible API (Grok / xAI by default via `LLM_BASE_URL` and `LLM_MODEL`).
- **Authentication:** Firebase Authentication + Firebase Admin SDK.

## 7. System Architecture
```text
[React + Vite Frontend]
   │  (Firebase ID Token in Authorization: Bearer <token>)
   ▼
[FastAPI REST API (backend/app/main.py)]
   ├── Security & Auth (app/core/security.py -> Firebase Admin verify_id_token)
   ├── File Processing (app/services/file_processing/parser.py -> Pandas/OpenPyXL/PyMuPDF/python-docx)
   ├── Preprocessing (app/services/preprocessing/pipeline.py -> Normalization + Language Detection)
   ├── AI Engine (app/services/analysis_orchestrator.py)
   │      ├── Sentiment & Aspects (app/services/sentiment/analyzer.py -> LLMClient)
   │      ├── Semantic Themes (app/services/themes/extractor.py -> TF-IDF/SVD or API Embeddings + KMeans + LLM)
   │      └── Complaints & Recs (app/services/recommendations/engine.py -> LLMClient)
   ├── Comparison Engine (app/services/comparison/engine.py)
   ├── Chatbot RAG (app/services/chatbot/assistant.py -> TF-IDF Retrieval + LLMClient)
   └── PDF Reports (app/services/reports/pdf_generator.py -> ReportLab)
   │
   ▼
[SQLite / PostgreSQL via SQLAlchemy ORM] + [uploads/ & generated_reports/ storage]
```

## 8. Complete Project Folder Structure
```text
project/
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   │   ├── analysis.py
│   │   │   ├── auth_settings.py
│   │   │   ├── chat.py
│   │   │   ├── comparisons.py
│   │   │   ├── events.py
│   │   │   ├── reports.py
│   │   │   └── uploads.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── logging_config.py
│   │   │   └── security.py
│   │   ├── database/
│   │   │   └── session.py
│   │   ├── models/
│   │   │   └── models.py
│   │   ├── schemas/
│   │   │   └── schemas.py
│   │   ├── services/
│   │   │   ├── chatbot/assistant.py
│   │   │   ├── comparison/engine.py
│   │   │   ├── file_processing/parser.py
│   │   │   ├── preprocessing/pipeline.py
│   │   │   ├── recommendations/engine.py
│   │   │   ├── reports/pdf_generator.py
│   │   │   ├── sentiment/analyzer.py
│   │   │   ├── themes/extractor.py
│   │   │   ├── analysis_orchestrator.py
│   │   │   └── llm_client.py
│   │   └── main.py
│   ├── tests/
│   │   └── test_api_and_pipeline.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── charts/ChartCard.tsx
│   │   │   └── common/ (BrandLogo, ConfigAlert, EmptyState, ProtectedRoute)
│   │   ├── contexts/ (AuthContext, ToastContext)
│   │   ├── layouts/DashboardLayout.tsx
│   │   ├── pages/ (LandingPage, AuthPages, OverviewPage, UploadPage, EventsPage, AnalysisDashboardPage, ThemesPage, ComplaintsPage, RecommendationsPage, ComparisonPage, AssistantPage, VoiceAssistantPage, HistoryPage, SettingsPage)
│   │   ├── services/ (api.ts, firebase.ts)
│   │   ├── types/index.ts
│   │   ├── App.tsx
│   │   ├── index.css
│   │   └── main.tsx
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.ts
│   └── vite.config.ts
├── sample_data/
│   ├── ai_workshop_phase1_feedback.csv
│   ├── ai_workshop_phase2_feedback.xlsx
│   └── README_SAMPLE_DATA.md
├── uploads/
├── generated_reports/
├── .gitignore
└── README.md
```

## 9. Explanation of Every Major Module
- **`core/config.py` & `core/security.py`:** Loads `.env` settings, validates upload limits, initializes Firebase Admin SDK, verifies Bearer tokens, and isolates every user's workspace.
- **`services/file_processing/parser.py`:** Reads CSV, XLS, XLSX, PDF, and DOCX files, detects candidate columns (`feedback`, `question`, `name`, `email`, `date`, `language`), and produces preview rows.
- **`services/preprocessing/pipeline.py`:** Cleans whitespace, rejects empty or purely numeric values, tracks exact duplicates, detects script/language, and stores normalized text separately from original text.
- **`services/llm_client.py`:** Provider-agnostic OpenAI-compatible client supporting Grok (`https://api.x.ai/v1`) or any compatible endpoint configured via `.env`.
- **`services/sentiment/analyzer.py`:** Performs batched multilingual sentiment classification (`positive`, `negative`, `neutral`, `mixed`) and aspect-level opinion extraction with verbatim supporting quotes.
- **`services/themes/extractor.py`:** Embeds feedback (using API embeddings if configured, or hybrid word + character n-gram TF-IDF + TruncatedSVD locally), runs silhouette-guided K-Means clustering, and prompts the LLM to label and consolidate clusters into meaningful themes. Also computes stop-word-filtered keywords and n-gram phrases.
- **`services/recommendations/engine.py`:** Synthesizes severity-ranked complaints, highlights, participant suggestions, and grounded organizer recommendations.
- **`services/comparison/engine.py`:** Compares 2+ analyses using percentages and sample sizes, finding common, emerging, and disappearing themes.
- **`services/reports/pdf_generator.py`:** Uses ReportLab Platypus + vector `Pie`, `HorizontalBarChart`, and `VerticalBarChart` drawings to export formatted PDFs.
- **`services/chatbot/assistant.py`:** Uses TF-IDF cosine similarity retrieval over authorized feedback + structured report summaries to answer questions truthfully.

## 10. AI Analysis Workflow
1. User uploads file(s) and confirms column mapping (`/api/uploads/{id}/confirm`).
2. Preprocessing cleans and validates open-ended responses into the `feedback` table.
3. User runs AI Analysis (`/api/analysis/{id}/run`).
4. `LLMClient` verifies `LLM_API_KEY` is configured (returning HTTP 503 `LLM_NOT_CONFIGURED` honestly if absent).
5. Batched sentiment + aspect extraction runs and stores optional translations without touching `original_response`.
6. Semantic embeddings + K-Means + LLM cluster interpretation assign every valid response to a theme.
7. Complaint ranking, highlights, suggestions, temporal metrics (only if real dates exist), and recommendations are persisted to SQLite/PostgreSQL.

## 11. Sentiment Analysis Explanation
Every response receives an overall sentiment (`positive`, `negative`, `neutral`, or `mixed`), a confidence score, and an array of aspect objects (`{aspect, sentiment, confidence, supporting_text}`). For example, *"The speaker was excellent, but the practical sessions were too short"* is classified as `mixed` overall, with `Speaker: positive` and `Practical Sessions: negative`.

## 12. Theme Extraction Explanation
Instead of treating single repeated words as themes, the engine builds dense semantic vectors for each response (using translated text as a common cross-language representation when multilingual), groups similar responses via K-Means clustering (choosing `k` via silhouette score), and asks the LLM to name and consolidate clusters into human-readable themes (e.g., *Speaker & Teaching Quality*, *Hands-on Practical Sessions*). Organizers can also rename or merge themes in the **Theme Explorer**.

## 13. Aspect-Level Analysis Explanation
Aspects such as *Speaker*, *Practical Sessions*, *Time Management*, *Content Quality*, *Infrastructure*, and *Organization* are aggregated across all responses to show exact positive, negative, and neutral counts and percentages in stacked and grouped Recharts bar charts.

## 14. Complaint and Highlight Analysis
Negative and mixed responses are synthesized into ranked complaints with severity (`high`, `medium`, `low`), category, affected response count, and verbatim quotes. Positive responses are grouped into highlights, and explicit participant proposals are grouped under suggestions.

## 15. Comparison Analysis
Organizers can compare multiple phases of one workshop (e.g., Phase 1 vs. Phase 2) or different events (e.g., AI Workshop vs. Cybersecurity Workshop). All sentiment rates and theme shares are **normalized to percentages** and displayed alongside sample sizes (`n=...`) so larger datasets never create false impressions of improvement.

## 16. Chatbot and Voice Assistant
- **Feedback Intelligence Assistant (`/dashboard/assistant`):** Supports choosing **Current Report**, **Selected Reports**, or **All Reports**, retrieves top semantically matching participant quotes via TF-IDF cosine similarity, and answers strictly from observed data.
- **Voice Assistant (`/dashboard/voice`):** Uses the browser's Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`) to transcribe spoken queries, displays/edits the transcript, queries `/api/chat`, and speaks answers aloud via `window.speechSynthesis` (with a **Stop Speaking** control and graceful text fallback if unsupported).

## 17. Multilingual Processing
Initial supported languages: **English (`en`)**, **Telugu (`te`)**, **Hindi (`hi`)**, **Tamil (`ta`)**, **Kannada (`kn`)**, and **Malayalam (`ml`)**, plus **Mixed Language (`mixed`)**. Unicode block script counting detects Indian scripts reliably even on short responses, while `langdetect` handles longer text. Original responses are always stored verbatim in `original_response`; optional translations are stored separately in `translated_response`.

## 18. Database Design
Implemented in `backend/app/models/models.py` with SQLAlchemy ORM (`sqlite` default, `postgresql+psycopg` compatible):
- `users` (`user_id`, `firebase_uid`, `email`, `username`, `display_name`, `preferred_language`, `theme_preference`, `created_at`)
- `organizations` (`organization_id`, `name`, `owner_id`, `created_at`)
- `events` (`event_id`, `organization_id`, `title`, `description`, `event_type`, `event_date`, `created_at`)
- `phases` (`phase_id`, `event_id`, `phase_name`, `phase_order`, `phase_date`, `created_at`)
- `uploads` (`upload_id`, `user_id`, `event_id`, `phase_id`, `filename`, `stored_path`, `file_hash`, `file_type`, `file_size_bytes`, `column_mapping`, `processing_status`, `row_count`, `valid_count`, `invalid_count`, `duplicate_count`, `upload_date`)
- `feedback` (`feedback_id`, `upload_id`, `question`, `original_response`, `normalized_response`, `translated_response`, `participant_id`, `participant_name`, `participant_email`, `language`, `is_duplicate`, `is_valid`, `response_date`, `overall_sentiment`, `sentiment_confidence`, `aspect_sentiments`, `assigned_theme`)
- `analysis` (`analysis_id`, `upload_id`, `user_id`, `overall_summary`, `sentiment_results`, `theme_results`, `aspect_results`, `complaint_results`, `highlight_results`, `suggestion_results`, `keyword_results`, `temporal_results`, `recommendations`, `language_distribution`, `target_language`, `llm_provider`, `llm_model`, `analysis_limitations`, `created_at`)
- `theme_details` (`theme_id`, `analysis_id`, `theme_name`, `frequency`, `percentage`, `sentiment_distribution`, `representative_feedback`, `main_insights`)
- `comparisons` (`comparison_id`, `user_id`, `title`, `comparison_type`, `event_ids`, `analysis_ids`, `comparison_results`, `created_at`)
- `reports` (`report_id`, `analysis_id`, `comparison_id`, `user_id`, `report_type`, `language`, `report_path`, `generated_at`)
- `chat_history` (`chat_id`, `user_id`, `report_context`, `message`, `response`, `sources`, `created_at`)

## 19. API Endpoint Documentation
Interactive Swagger docs are available at `http://localhost:8000/docs` when running the backend.
- `GET /api/health` — Server status & configuration diagnostics
- `GET /api/auth/me` — Current authenticated user profile
- `GET /api/settings`, `PUT /api/settings` — Read/update language, theme, username, display name
- `POST /api/events`, `GET /api/events`, `GET /api/events/{event_id}`, `DELETE /api/events/{event_id}`
- `POST /api/events/{event_id}/phases`, `GET /api/events/{event_id}/phases`
- `POST /api/uploads`, `POST /api/uploads/{upload_id}/confirm`, `GET /api/uploads`, `GET /api/uploads/{upload_id}`, `DELETE /api/uploads/{upload_id}`
- `POST /api/analysis/{upload_id}/run`, `GET /api/analysis`, `GET /api/analysis/{analysis_id}`, `GET /api/analysis/{analysis_id}/dashboard`, `POST /api/analysis/{analysis_id}/themes/rename`, `POST /api/analysis/{analysis_id}/themes/merge`, `DELETE /api/analysis/{analysis_id}`
- `POST /api/comparisons`, `GET /api/comparisons`, `GET /api/comparisons/{comparison_id}`, `DELETE /api/comparisons/{comparison_id}`
- `POST /api/reports/{analysis_id}/generate`, `POST /api/reports/comparison/{comparison_id}/generate`, `GET /api/reports`, `GET /api/reports/{report_id}/download`, `DELETE /api/reports/{report_id}`
- `POST /api/chat`, `GET /api/chat/history`, `DELETE /api/chat/history`

## 20. Installation Prerequisites
- **Python 3.10+** (verified on Python 3.14)
- **Node.js 18+** and **npm** (verified on Node v26 / npm 12)
- A **Firebase project** (for Authentication)
- A **Grok (xAI) API key** (or another OpenAI-compatible API key)

## 21–24. Backend Setup, Virtual Environment & Dependency Installation (Windows PowerShell)
Open **Terminal 1 (Backend PowerShell)** in the project root:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## 25. Firebase Configuration
1. Go to the [Firebase Console](https://console.firebase.google.com/) and create a project.
2. Under **Build → Authentication → Sign-in method**, enable **Email/Password** and **Google**.
3. Register a **Web App** in Project Settings and copy the public config keys into `frontend/.env` (`VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, etc.).
4. Under **Project Settings → Service Accounts**, click **Generate new private key**, save the JSON securely inside `backend/` (never commit it to Git!), and set `FIREBASE_CREDENTIALS_PATH=./your-service-account.json` in `backend/.env`.

## 26. Grok API Configuration
1. Sign in to the [xAI Console](https://console.x.ai/) and create an API key.
2. Set in `backend/.env`:
```env
LLM_PROVIDER=grok
LLM_API_KEY=xai-your-actual-key-here
LLM_BASE_URL=https://api.x.ai/v1
LLM_MODEL=grok-3-mini
```
3. To switch providers later (e.g., OpenAI or a local OpenAI-compatible server), simply update `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY`—no code changes required.

## 27. Environment Variable Setup
- **Backend (`backend/.env`):** Copy from `backend/.env.example` and fill in `LLM_API_KEY` and Firebase Admin credentials. For quick local testing before setting up Firebase, you may temporarily set `ALLOW_DEV_AUTH_BYPASS=true` in `backend/.env` (never use in production).
- **Frontend (`frontend/.env`):** Copy from `frontend/.env.example` and fill in `VITE_FIREBASE_*` keys.

## 28. Database Initialization
Tables are created automatically via SQLAlchemy (`Base.metadata.create_all`) when FastAPI starts (`backend/app/main.py` lifespan). To switch to PostgreSQL later, change `DATABASE_URL` in `backend/.env` to `postgresql+psycopg://user:password@host:5432/dbname` and install `psycopg[binary]`.

## 29. Running the Frontend and Backend (Windows PowerShell)
**Terminal 1 — Backend:**
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```
**Terminal 2 — Frontend:**
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
Open `http://localhost:5173` in your browser.

## 30. How to Upload a Feedback File
1. Sign in and navigate to **Upload Feedback** in the sidebar.
2. Choose an existing event/phase or enter a new event title.
3. Drag and drop `.csv`, `.xls`, `.xlsx`, `.pdf`, or `.docx` files (up to 50 MB).
4. Review the preview table and verify the mapped **Feedback / Response Column**, optional **Question**, **Name**, **Email**, **Language**, and **Date** columns.

## 31. How to Run Analysis
Click **Confirm & Run AI Analysis**. The backend preprocesses valid open-ended responses, executes sentiment + aspect extraction + semantic theme clustering + recommendations, and redirects you to the **Analysis Dashboard**.

## 32. How to Understand Dashboard Charts
- **Green (`#22A06B`):** Positive sentiment.
- **Red (`#E35D6A`):** Negative sentiment.
- **Slate (`#8B8BA7`):** Neutral sentiment.
- **Amber (`#E59838`):** Mixed sentiment (responses containing both praise and complaints).
- **Word Cloud vs. Themes:** The Word Cloud shows raw token frequencies after stop-word removal; **Themes** represent semantic clusters of meaning.

## 33. How to Generate PDF Reports
Click **Download PDF Report** at the top of the **Analysis Dashboard** (or **Download Comparison PDF** on **Comparison Reports**). Generated PDFs are also saved in **Report History**.

## 34. How to Compare Workshops
Open **Comparison Reports**, choose *Multiple Phases* or *Different Events*, select 2+ completed analyses, and click **Run Comparison Analysis**.

## 35. How to Use the Chatbot
Open **AI Assistant**, choose your context (**Current Report**, **Selected Reports**, or **All Reports**), and ask questions. Every answer cites retrieved participant quotes.

## 36. How to Use Voice Assistance
Open **Voice Assistant**, select your preferred language, click the microphone button, verify the recognized transcript, and submit to hear the spoken answer.

## 37–38. Sample Feedback Dataset & Example Expected Analysis
Try uploading `sample_data/ai_workshop_phase1_feedback.csv` and `sample_data/ai_workshop_phase2_feedback.xlsx`. Phase 1 contains English, Telugu, Hindi, mixed sentiment (*speaker praised, practical sessions short*), infrastructure complaints (*projector, Wi-Fi*), and suggestions (*share starter GitHub repo early*).

## 39. Troubleshooting
- **503 `LLM_NOT_CONFIGURED`:** Add a valid `LLM_API_KEY` in `backend/.env` and restart `uvicorn`.
- **401 Unauthorized / Firebase errors:** Ensure `frontend/.env` and `backend/.env` reference the same Firebase project, or enable `ALLOW_DEV_AUTH_BYPASS=true` for local development only.
- **Speech Recognition unavailable:** Web Speech API works best in Chrome/Edge; use the editable query box fallback in other browsers.

## 40. Security and Privacy Considerations
- Firebase Admin keys and `LLM_API_KEY` remain strictly on the backend and are ignored by `.gitignore`.
- Every API route enforces `user_id` ownership so users cannot view or delete another user's events, uploads, PDFs, or chat history.
- Uploaded files are size-checked (50 MB max) and extension-validated.

## 41. Known Limitations
- Very small datasets (< 5 responses) yield fewer distinct semantic clusters.
- Non-English transcription/TTS quality in the Voice Assistant depends on the user's browser and OS voice packs.
- Google Sheets direct OAuth import is reserved as a future extension.

## 42. Future Enhancements
- Direct Google Sheets connector.
- Scheduled automated email digests of PDF reports.
- Multi-user organization RBAC (Admin / Reviewer / Viewer roles).
