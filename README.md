<div align="center">
  <img src="frontend/public/favicon.svg" alt="ZYRA Logo" width="84" height="84" />
  <h1>ZYRA — Workshop Feedback Sentiment &amp; Theme Analyzer</h1>
  <p><strong>Your Response Analytics — AI-Powered Qualitative Feedback Intelligence for 100,000+ Open-Ended Responses</strong></p>

  <p>
    <a href="https://zyra-bu2wsmp9v-ctrla.vercel.app">Live Web App</a> •
    <a href="https://zyra-4m2l.onrender.com/docs">API Swagger Docs</a> •
    <a href="#6-system-architecture-diagram">Architecture</a> •
    <a href="#9-backend-installation-instructions">Setup Guide</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/React-18.3.1-0D9488?style=flat-square&logo=react&logoColor=white" alt="React 18.3.1" />
    <img src="https://img.shields.io/badge/TypeScript-5.7.2-0F766E?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript 5.7.2" />
    <img src="https://img.shields.io/badge/FastAPI-0.115+-14B8A6?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI 0.115+" />
    <img src="https://img.shields.io/badge/Python-3.12%2B-0D7A72?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+" />
    <img src="https://img.shields.io/badge/Scale-100K%2B%20Rows-094D48?style=flat-square" alt="100K+ Rows Supported" />
  </p>
</div>

---

## Table of Contents
1. [Project Overview & Problem Statement](#1-project-overview--problem-statement)
2. [Live Demo Links](#2-live-demo-links)
3. [Application Screenshots](#3-application-screenshots)
4. [Feature Descriptions](#4-feature-descriptions)
5. [System Architecture Diagram](#5-system-architecture-diagram)
6. [Technology Stack with Versions](#6-technology-stack-with-versions)
7. [Repository Folder Structure](#7-repository-folder-structure)
8. [Backend Installation Instructions](#8-backend-installation-instructions)
9. [Frontend Installation Instructions](#9-frontend-installation-instructions)
10. [Environment Variables (.env.example)](#10-environment-variables-envexample)
11. [API Endpoint Documentation](#11-api-endpoint-documentation)
12. [Authentication & Security Documentation](#12-authentication--security-documentation)
13. [Deployment Instructions](#13-deployment-instructions)
14. [Future Enhancements](#14-future-enhancements)
15. [Contribution Guidelines](#15-contribution-guidelines)
16. [License & Acknowledgements](#16-license--acknowledgements)

---

## 1. Project Overview & Problem Statement

### Overview
**ZYRA (Your Response Analytics)** is a production-grade, full-stack qualitative feedback analytics platform engineered exclusively for **open-ended textual responses** collected during workshops, technical bootcamps, college seminars, faculty development programs, and corporate trainings. Organizers upload spreadsheets or documents (`CSV`, `XLS`, `XLSX`, `PDF`, `DOCX`) of any dataset size — from compact classroom sheets to **100,000+ rows (1 lakh+)** — and receive aspect-level sentiment intelligence, semantic theme clusters, severity-ranked complaints, actionable AI recommendations, motive-driven comparisons, Unicode ReportLab PDF reports, and a grounded **Ask Zyra** chatbot + regional voice assistant.

### Problem Statement
- **Manual Review Bottleneck:** Reading hundreds or thousands of unstructured comments manually is slow, subjective, and inconsistent.
- **Mixed-Opinion Blind Spots:** Traditional tools fail to split compound responses such as *"The keynote speaker was inspiring, but the hands-on lab time was too short."*
- **Multilingual & Code-Mixed Complexity:** Real-world events collect comments across **English, Telugu, Hindi, Tamil, Kannada, Malayalam**, and mixed regional phrasing (e.g., *Tenglish* / *Hinglish*) that keyword rules alone miss.
- **Skewed Phase Comparisons:** Comparing a 500-response workshop phase against a 120-response phase using raw counts creates misleading improvement metrics unless normalized to percentages.
- **Cloud Cost, Token Limits & Memory Walls:** Sending tens of thousands of rows directly to cloud LLMs exhausts token-per-minute (TPM) quotas and crashes 512 MB cloud containers without a hybrid edge-cloud architecture.

---

## 2. Live Demo Links

| Service | Platform | Live URL |
| :--- | :--- | :--- |
| **ZYRA Web Application** | Vercel | https://zyra-bu2wsmp9v-ctrla.vercel.app |
| **ZYRA Production Alias** | Vercel (`main` branch) | https://zyra-git-main-ctrla.vercel.app |
| **ZYRA REST API (Swagger UI)** | Render (Docker) | https://zyra-4m2l.onrender.com/docs |
| **API Health Check** | Render (Docker) | https://zyra-4m2l.onrender.com/api/health |

> Note: Render free-tier instances sleep after inactivity; the initial API request may take ~30–50 seconds for container warm-up.

---

## 3. Application Screenshots

> Place exported `.png` captures inside `docs/screenshots/` using the filenames below to showcase the live interface in GitHub.

| Landing Page & Auth | Upload & Live Pipeline Visualizer |
| :---: | :---: |
| ![ZYRA Landing Page](docs/screenshots/landing-page.png) | ![Upload and Live Pipeline](docs/screenshots/upload-pipeline.png) |
| *Teal & Mint SaaS interface with 6-language UI switcher* | *Any-size file upload, column mapping & 4-stage live progress visualizer* |

| Interactive Analytics Dashboard | Motive-Driven Comparison Reports |
| :---: | :---: |
| ![Analytics Dashboard](docs/screenshots/analytics-dashboard.png) | ![Comparison Reports](docs/screenshots/comparison-reports.png) |
| *Sentiment breakdown, 7-aspect bars, TF-IDF theme clusters & word cloud* | *Percentage-normalized phase/event trajectories & theme prevalence heatmap* |

| Ask Zyra AI & Regional Voice Assistant | ReportLab Unicode PDF Export |
| :---: | :---: |
| ![Ask Zyra Assistant](docs/screenshots/ask-zyra-assistant.png) | ![PDF Report Output](docs/screenshots/pdf-report.png) |
| *RAG-grounded Q&A + Speech-to-Text / Text-to-Speech in 6 languages* | *Multi-script PDF with embedded vector charts & response table* |

---

## 4. Feature Descriptions

- **Any-Size Multi-Format Ingestion:** Single-file uploader (`/dashboard/upload`) accepts `.csv`, `.xls`, `.xlsx`, `.pdf`, and `.docx` files (`MAX_UPLOAD_SIZE_MB=0`) via 1 MB chunked streaming, SHA-256 duplicate file checks, automatic column suggestion, interactive preview mapping, and an animated **4-stage Analysis Visualizer** with `sessionStorage` resume across page switches.
- **Hybrid Multi-Model NLP Pipeline (10 to 100,000+ Rows):**
  - *Small datasets (`<= 45` rows):* Compact LLM tuple batching extracts overall sentiment, aspect opinions, complaints, highlights, suggestions, and optional translations in token-efficient JSON arrays.
  - *Large datasets (`> 45` up to `100,000+` rows):* Local vectorized `HybridVectorNLPEngine` scores polarity, negation windows, contrast clauses, and 7 workshop aspects in seconds inside < 512 MB RAM, paired with stratified LLM calibration and bounded 2,500-row database bulk writes.
- **Aspect-Level Sentiment Classification:** Evaluates each comment into `Positive`, `Negative`, `Neutral`, or `Mixed` along with per-aspect sentiment across *Speaker / Instructor*, *Practical / Hands-on Sessions*, *Content & Curriculum*, *Time Management & Pacing*, *Infrastructure & Logistics*, *Organization & Support*, and *Engagement & Value*.
- **Semantic Theme Discovery & Interactive Editing:** Combines Word `(1,2)` + Character `char_wb (3,5)` TF-IDF matrices, `TruncatedSVD`, and Silhouette-tuned `KMeans` (`<= 2,500` rows) or `MiniBatchKMeans` (`> 2,500` rows) with LLM cluster labeling. Users can inspect quotes, **rename**, or **merge** themes live.
- **Ranked Complaints, Highlights & AI Recommendations:** Deduplicates recurring issues ranked by severity (`high`, `medium`, `low`), surfaces organizer highlights and participant suggestions, and supports on-demand **Regenerate Recommendations**.
- **Motive-Driven Multi-File Comparisons:** Upload 2+ feedback files directly (`/dashboard/comparisons`) or compare saved analyses with a required **Comparison Motive**, percentage-normalized sentiment KPIs, line trajectory charts, and theme prevalence matrices.
- **Grounded Ask Zyra Chatbot & Regional Voice Assistant:** Floating drawer and dedicated `/dashboard/assistant` workspace powered by TF-IDF cosine similarity retrieval (`top_k = 12`) to cite real participant quotes in clean plain text (no markdown asterisks) with Web Speech API voice input and language-matched speech output across **English, Telugu, Hindi, Tamil, Kannada, and Malayalam**.
- **Unicode ReportLab PDF Reports:** Generates downloadable PDFs featuring ZYRA branding, metadata, Executive Summary, Sentiment Pie Chart, Aspect Breakdown, Deduplicated Complaints, Theme Bar Chart, Highlights, Suggestions, AI Recommendations, **Original Participant Responses Table**, and **Conclusion**.

---

## 5. System Architecture Diagram

```mermaid
flowchart LR
    subgraph Client ["Presentation Layer (Vercel)"]
        SPA["React 18.3 + TypeScript 5.7 + Vite 6 SPA"]
        Charts["Recharts 2.15 + AnalysisVisualizer"]
        Voice["Ask Zyra RAG UI + Web Speech API"]
    end

    subgraph Identity ["Security & Email Verification"]
        Firebase["Firebase Auth (Email/Password + Inbox Verification)"]
        Validator["DNS-over-HTTPS MX + SMTP Email Validator"]
        Cookies["HttpOnly HMAC-SHA256 Cookies (zyra_session)"]
    end

    subgraph Backend ["Application & Worker Tier (Render Docker)"]
        FastAPI["FastAPI 0.115+ & Pydantic v2"]
        Workers["Async Analysis & Comparison Background Jobs"]
        PDF["ReportLab 4.2 Unicode PDF Engine"]
    end

    subgraph AI ["Hybrid AI & Storage Layer"]
        Vector["Local Vectorized NLP + TF-IDF + SVD + MiniBatchKMeans"]
        Groq["Groq API: qwen/qwen3.8-27b + allam-2-7b Failover"]
        DB["SQLite (WAL) / PostgreSQL (psycopg) + /data Persistent Disk"]
    end

    Client <-->|"HTTPS REST + CORS + Credentials Cookies"| Backend
    Identity --> Backend
    FastAPI --> Workers --> AI
    Backend --> DB
```

---

## 6. Technology Stack with Versions

### Frontend (`frontend/package.json`)
| Package | Version | Role |
| :--- | :--- | :--- |
| **React / React DOM** | `^18.3.1` | Component-based SPA UI & Concurrent Rendering |
| **TypeScript** | `^5.7.2` | Strict static typing |
| **Vite / `@vitejs/plugin-react`** | `^6.0.6` / `^4.3.4` | Fast HMR dev server & optimized production bundler |
| **Tailwind CSS** | `^3.4.17` | Utility-first styling, Teal/Mint theme & dark mode |
| **Recharts** | `^2.15.0` | Pie, Donut, Bar, Stacked Bar, Line & Trajectory charts |
| **Framer Motion** | `^11.15.0` | Smooth page transitions & interactive pipeline animations |
| **React Router DOM** | `^6.28.1` | Client-side routing & protected workspace guards |
| **Firebase Web SDK** | `^11.10.0` | Email/Password auth, password reset & ID token management |
| **Axios** | `^1.7.9` | Credentialed HTTP API client |
| **Lucide React** | `^0.468.0` | Crisp UI iconography |
| **Node.js / npm (tested runtime)** | `v26.4.0` / `12.0.1` (`Node 18+` supported) | Build & local tooling runtime |

### Backend (`backend/requirements.txt` & Docker)
| Package / Runtime | Version | Role |
| :--- | :--- | :--- |
| **Python** | `3.12-slim` (Docker) / `3.14` tested | Core backend runtime |
| **FastAPI** | `>= 0.115.0` | Async REST API framework & OpenAPI docs |
| **Uvicorn (`[standard]`)** | `>= 0.32.0` | ASGI server |
| **Pydantic / `pydantic-settings`** | `>= 2.9.0` / `>= 2.6.0` | Schema validation & typed `.env` configuration |
| **SQLAlchemy** | `>= 2.0.36` | ORM, chunked bulk inserts/updates & multi-DB support |
| **`psycopg[binary]`** | `>= 3.2.0` | PostgreSQL adapter for production databases |
| **Pandas / OpenPyXL** | `>= 2.2.3` / `>= 3.1.5` | Tabular CSV, XLS & XLSX ingestion |
| **PyMuPDF (`fitz`) / `python-docx`** | `>= 1.24.10` / `>= 1.1.2` | PDF & Word DOCX open-ended response extraction |
| **Scikit-Learn / NumPy** | `>= 1.5.2` / `>= 2.1.0` | TF-IDF, `TruncatedSVD`, `KMeans`, `MiniBatchKMeans`, cosine RAG |
| **`langdetect`** | `>= 1.0.9` | Statistical language detection alongside Unicode script scanning |
| **ReportLab** | `>= 4.2.5` | Multi-script PDF export (`Noto`, `DejaVu`, `Nirmala UI`) |
| **HTTPX** | `>= 0.28.0` | Async/sync OpenAI-compatible Groq & DNS-over-HTTPS client |
| **Firebase Admin SDK** | `>= 6.6.0` | Server-side Firebase ID token verification |
| **`python-multipart` / `python-dotenv`** | `>= 0.0.17` / `>= 1.0.1` | Multipart file streaming & `.env` loading |
| **Pytest** | `>= 8.3.3` | Automated API & pipeline verification |

---

## 7. Repository Folder Structure

```text
project/
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   │   ├── analysis.py              # Run analysis, dashboard data, theme edit, regenerate recs
│   │   │   ├── auth_settings.py         # /auth/me, validate-email, HttpOnly cookies, /settings
│   │   │   ├── chat.py                  # Ask Zyra RAG Q&A & chat history
│   │   │   ├── comparisons.py           # Saved & multi-file async comparison jobs
│   │   │   ├── events.py                # Event & workshop phase CRUD
│   │   │   ├── reports.py               # ReportLab PDF generation & file download
│   │   │   └── uploads.py               # Single-file upload, chunked confirmation & polling
│   │   ├── core/
│   │   │   ├── config.py                # Pydantic Settings, CORS, cookie, LLM & Firebase config
│   │   │   ├── logging_config.py        # Structured application logging
│   │   │   └── security.py              # Firebase Admin SDK init, token & HMAC cookie verification
│   │   ├── database/
│   │   │   └── session.py               # SQLAlchemy engine (SQLite WAL / PostgreSQL)
│   │   ├── models/
│   │   │   └── models.py                # User, Organization, Event, Phase, Upload, Feedback, Analysis, Comparison, Report, ChatHistory
│   │   ├── schemas/
│   │   │   └── schemas.py               # Pydantic request/response contracts
│   │   ├── services/
│   │   │   ├── chatbot/assistant.py     # TF-IDF cosine RAG + plain-text Ask Zyra responder
│   │   │   ├── comparison/engine.py     # Percentage-normalized multi-event/phase comparison
│   │   │   ├── file_processing/parser.py# CSV/XLS/XLSX/PDF/DOCX streaming parser & column detector
│   │   │   ├── preprocessing/pipeline.py# Cleanup, validation, deduplication & script scanning
│   │   │   ├── recommendations/engine.py# Complaints, highlights & grounded AI recommendations
│   │   │   ├── reports/pdf_generator.py # ReportLab PDF builder with charts & responses table
│   │   │   ├── sentiment/analyzer.py    # Compact tuple LLM + vectorized multilingual scorer
│   │   │   ├── themes/extractor.py      # TF-IDF + SVD + KMeans/MiniBatchKMeans + LLM naming
│   │   │   ├── analysis_orchestrator.py # Low-RAM batched analysis pipeline
│   │   │   ├── email_validator.py       # DNS-over-HTTPS MX + SMTP email existence verifier
│   │   │   └── llm_client.py            # Rate-limit-aware Groq OpenAI-compatible client
│   │   └── main.py                      # FastAPI app, lifespan migrations, CORS & /api/health
│   ├── tests/
│   │   └── test_api_and_pipeline.py     # End-to-end API, auth, upload & analysis test suite
│   ├── .env.example
│   ├── Dockerfile                       # Python 3.12-slim + Noto/DejaVu fonts + /data volume
│   └── requirements.txt
├── frontend/
│   ├── public/
│   │   └── favicon.svg                  # ZYRA vector brand logo
│   ├── src/
│   │   ├── components/
│   │   │   ├── auth/
│   │   │   ├── charts/ChartCard.tsx
│   │   │   ├── chatbot/                 # FloatingZyraAssistant.tsx & ZyraChatPanel.tsx
│   │   │   ├── common/                  # BrandLogo, ConfigAlert, CookieBanner, EmptyState, ProtectedRoute
│   │   │   └── upload/                  # AnalysisVisualizer.tsx (4-stage animated pipeline)
│   │   ├── contexts/                    # AuthContext.tsx & ToastContext.tsx
│   │   ├── layouts/DashboardLayout.tsx
│   │   ├── pages/                       # Landing, Auth, Overview, Upload, AnalysisDashboard, Complaints, Recommendations, Comparisons, Assistant, History, Settings
│   │   ├── services/                    # api.ts & firebase.ts
│   │   ├── types/index.ts
│   │   ├── App.tsx
│   │   ├── index.css
│   │   └── main.tsx
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── vercel.json                      # Vercel SPA rewrite configuration
│   └── vite.config.ts
├── sample_data/
│   ├── ai_workshop_phase1_feedback.csv
│   ├── ai_workshop_phase2_feedback.xlsx
│   └── README_SAMPLE_DATA.md
├── GLOBAL_HOSTING_GUIDE.md
├── render.yaml                          # Render Blueprint (Docker backend + Static frontend)
├── .gitignore
└── README.md
```

---

## 8. Backend Installation Instructions

**Prerequisites:** Python `3.10+` (`3.12` / `3.14` verified), Git, a Firebase project, and a Groq (or OpenAI-compatible) API key.

1. **Navigate to the backend folder and create a virtual environment:**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `source .venv/bin/activate`)*

2. **Install Python dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Create your local environment file:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `backend/.env` and set `SECRET_KEY`, `LLM_API_KEY`, `FIREBASE_PROJECT_ID`, and either `FIREBASE_CREDENTIALS_PATH` or `FIREBASE_CREDENTIALS_JSON`.

4. **Start the FastAPI development server:**
   ```powershell
   python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
   Verify health at `http://127.0.0.1:8000/api/health` and Swagger docs at `http://127.0.0.1:8000/docs`.

5. **Run the automated backend test suite:**
   ```powershell
   .\.venv\Scripts\python.exe -m pytest tests -v
   ```

---

## 9. Frontend Installation Instructions

**Prerequisites:** Node.js `18+` (`v26.4.0` verified) and `npm`.

1. **Navigate to the frontend folder and install packages:**
   ```powershell
   cd frontend
   npm install
   ```

2. **Create your local frontend environment file:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Fill in your Firebase Web App keys (`VITE_FIREBASE_*`) and keep `VITE_API_BASE_URL=http://localhost:8000/api` for local development.

3. **Start the Vite development server:**
   ```powershell
   npm run dev
   ```
   Open `http://localhost:5173`.

4. **Build for production (type-check + bundle):**
   ```powershell
   npm run build
   ```

---

## 10. Environment Variables (`.env.example`)

> **`.env.example` vs `.env`:** `.env.example` is a safe template committed to Git. Copy it to `.env` locally (never commit `.env`), or enter the values directly in your Render and Vercel Environment Variables dashboards in production.

### Backend (`backend/.env.example`)
| Variable | Default / Example | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `ZYRA — Workshop Feedback Sentiment & Theme Analyzer` | Service title shown in OpenAPI & `/api/health` |
| `APP_ENV` | `development` (`production` on Render) | Switches secure cookie & dev-bypass safeguards |
| `DEBUG` | `true` (`false` on Render) | Enables verbose development logging |
| `SECRET_KEY` | `replace-with-a-long-random-secret-key` | Secret key used to sign HMAC-SHA256 session cookies |
| `CORS_ORIGINS` | `http://localhost:5173,...,https://zyra-bu2wsmp9v-ctrla.vercel.app` | Comma-separated allowed frontend origins |
| `CORS_ORIGIN_REGEX` | `^https://.*\.vercel\.app$` | Optional regex for Vercel preview URLs |
| `SESSION_COOKIE_NAME` | `zyra_session` | `HttpOnly` auth cookie name |
| `SESSION_COOKIE_MAX_AGE_SECONDS` | `604800` | Session cookie lifetime (7 days) |
| `COOKIE_SECURE` | `false` (`true` automatically in production) | Enforces HTTPS-only cookie transmission |
| `COOKIE_SAMESITE` | `lax` (`none` automatically in production) | Cross-site cookie attribute for Vercel ↔ Render |
| `DATABASE_URL` | `sqlite:///./workshop_feedback.db` | SQLite locally or `postgresql://...` in cloud |
| `UPLOAD_DIR` / `REPORT_DIR` | `../uploads` / `../generated_reports` | File storage paths (`/data/uploads` & `/data/reports` on Render) |
| `MAX_UPLOAD_SIZE_MB` | `0` | Maximum upload size (`0` accepts datasets of any size) |
| `LLM_PROVIDER` | `groq` | Configured LLM provider identifier |
| `LLM_API_KEY` | `your-groq-api-key-here` | Groq / OpenAI-compatible API secret key |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible API base URL |
| `LLM_MODEL` | `qwen/qwen3.8-27b` | Primary reasoning/synthesis model |
| `LLM_SECONDARY_MODEL` | `allam-2-7b` | Secondary model used for failover / fast tier |
| `LLM_EMBEDDING_MODEL` | *(empty)* | Optional remote embedding model (blank uses local TF-IDF/SVD) |
| `LLM_TIMEOUT_SECONDS` | `90` | HTTP timeout for LLM calls |
| `LLM_MAX_OUTPUT_TOKENS` | `850` | Token cap respecting Groq OTPM/TPM limits |
| `EMBEDDING_BACKEND` | `auto` | Embedding backend selection (`auto`, local TF-IDF+SVD) |
| `FIREBASE_CREDENTIALS_PATH` | *(empty locally or path to JSON)* | Path to Firebase service account JSON (local dev) |
| `FIREBASE_CREDENTIALS_JSON` | *(single-line JSON string)* | Inline or base64 service account JSON (recommended on Render) |
| `FIREBASE_PROJECT_ID` | `your-firebase-project-id` | Firebase project ID matching the frontend Web App |
| `ALLOW_DEV_AUTH_BYPASS` | `false` | Local test bypass flag (automatically disabled in `production`) |

### Frontend (`frontend/.env.example`)
| Variable | Description |
| :--- | :--- |
| `VITE_FIREBASE_API_KEY` | Public Firebase Web API key |
| `VITE_FIREBASE_AUTH_DOMAIN` | `<project-id>.firebaseapp.com` |
| `VITE_FIREBASE_PROJECT_ID` | Firebase project ID |
| `VITE_FIREBASE_STORAGE_BUCKET` | `<project-id>.appspot.com` |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | Firebase Cloud Messaging sender ID |
| `VITE_FIREBASE_APP_ID` | Firebase Web App ID |
| `VITE_API_BASE_URL` | `http://localhost:8000/api` locally, or `https://<your-backend>.onrender.com/api` on Vercel |

---

## 11. API Endpoint Documentation

All protected routes live under `/api` and accept either `Authorization: Bearer <firebase-id-token>` or the signed `zyra_session` `HttpOnly` cookie.

| Domain | Method & Path | Purpose |
| :--- | :--- | :--- |
| **Health** | `GET /api/health` | Service status, LLM & Firebase configuration readiness |
| **Auth & Cookies** | `GET /api/auth/me` | Fetch current authenticated user profile |
| | `POST /api/auth/validate-email` | Verify real domain MX records & SMTP deliverability |
| | `POST /api/auth/session/cookie` | Exchange verified token for `HttpOnly` session + preference cookies |
| | `POST /api/auth/session/logout` | Clear active session cookies |
| | `GET /api/settings`, `PUT /api/settings` | Read/update UI language, theme, username & display name |
| **Events & Phases** | `POST /api/events`, `GET /api/events`, `GET /api/events/{event_id}`, `DELETE /api/events/{event_id}` | Manage workshops/events |
| | `POST /api/events/{event_id}/phases`, `GET /api/events/{event_id}/phases` | Organize iterative phases per event |
| **Uploads** | `POST /api/uploads` | Single-file upload (`CSV`, `XLS`, `XLSX`, `PDF`, `DOCX`) |
| | `POST /api/uploads/{upload_id}/confirm` | Apply column mapping and bulk-insert valid `feedback` rows |
| | `GET /api/uploads`, `GET /api/uploads/{upload_id}?include_preview=true\|false`, `DELETE /api/uploads/{upload_id}` | List uploads, lightweight status poll, or delete |
| **Analysis** | `POST /api/analysis/{upload_id}/run` | Execute full sentiment, theme & recommendations pipeline (`?async_mode=true`) |
| | `GET /api/analysis`, `GET /api/analysis/{analysis_id}`, `GET /api/analysis/{analysis_id}/dashboard` | Retrieve saved analyses and chart-ready payloads |
| | `POST /api/analysis/{analysis_id}/themes/rename`, `POST /api/analysis/{analysis_id}/themes/merge` | Interactive theme management |
| | `POST /api/analysis/{analysis_id}/recommendations/regenerate` | Regenerate AI recommendations |
| | `DELETE /api/analysis/{analysis_id}` | Delete user-owned analysis |
| **Comparisons** | `POST /api/comparisons` | Compare 2+ completed analyses with mandatory comparison motive |
| | `POST /api/comparisons/upload-and-compare` | Upload 2+ raw files and run async comparison job |
| | `GET /api/comparisons/jobs/{job_id}`, `GET /api/comparisons`, `GET /api/comparisons/{comparison_id}`, `DELETE /api/comparisons/{comparison_id}` | Poll background comparison job & manage saved comparisons |
| **PDF Reports** | `POST /api/reports/{analysis_id}/generate`, `POST /api/reports/comparison/{comparison_id}/generate` | Build formatted Unicode PDF reports |
| | `GET /api/reports`, `GET /api/reports/{report_id}/download`, `DELETE /api/reports/{report_id}` | List, download, and delete generated PDFs |
| **Ask Zyra Chat** | `POST /api/chat`, `GET /api/chat/history`, `DELETE /api/chat/history` | RAG-grounded conversational Q&A & history management |

---

## 12. Authentication & Security Documentation

- **Firebase Email Authentication + Inbox Verification:** Sign-up and sign-in use Firebase Web SDK Email/Password authentication with mandatory email inbox verification and backend token verification via `firebase-admin`.
- **Real Email Validation (`backend/app/services/email_validator.py`):** Before registration completes, `POST /api/auth/validate-email` rejects disposable domains (e.g., `mailinator.com`, `yopmail.com`), synthetic local parts, and unreachable domains by performing DNS-over-HTTPS MX lookups and SMTP verification probes.
- **Resilient Firebase Admin Initialization (`backend/app/core/security.py`):** Thread-safe, idempotent `init_firebase()` runs at FastAPI startup, cleanly parsing inline JSON (`FIREBASE_CREDENTIALS_JSON`, including escaped `\\n` keys and base64 payloads), file paths (`FIREBASE_CREDENTIALS_PATH`), or `FIREBASE_PROJECT_ID` without ever logging private keys.
- **Signed `HttpOnly` Cookies & Cross-Origin Safety:** `POST /api/auth/session/cookie` issues an HMAC-SHA256 signed `zyra_session` `HttpOnly` cookie (`SameSite=none; Secure` in production) alongside user preference cookies (`zyra_lang`, `zyra_theme`), accompanied by an interactive `CookieBanner`.
- **Strict Tenant Isolation & Safe Error Boundaries:** Every upload, feedback record, analysis, comparison, PDF report, and chat log is scoped to `current_user.user_id`. Production mode automatically enforces `ALLOW_DEV_AUTH_BYPASS=false`, CORS whitelists exact Vercel origins/regexes, and secret files (`.env`, service account JSONs) are excluded via `.gitignore`.

---

## 13. Deployment Instructions

For full multi-platform hosting notes, see [`GLOBAL_HOSTING_GUIDE.md`](GLOBAL_HOSTING_GUIDE.md).

### Option 1: Render Blueprint (`render.yaml` + `backend/Dockerfile`) + Vercel Frontend (`frontend/vercel.json`)

1. **Deploy the Backend on Render (Docker):**
   - Connect your GitHub repo on [Render Dashboard](https://dashboard.render.com) or use **New + → Blueprint** with `render.yaml`.
   - Service uses `backend/Dockerfile` (`python:3.12-slim` with `fonts-noto-core` & `fonts-dejavu-core` for Unicode PDFs) and mounts a persistent `/data` disk (`UPLOAD_DIR=/data/uploads`, `REPORT_DIR=/data/reports`).
   - Set environment variables: `APP_ENV=production`, `DEBUG=false`, `SECRET_KEY`, `CORS_ORIGINS`, `DATABASE_URL` (PostgreSQL or SQLite on `/data`), `LLM_API_KEY`, `LLM_MODEL=qwen/qwen3.8-27b`, `LLM_SECONDARY_MODEL=allam-2-7b`, `FIREBASE_PROJECT_ID`, and `FIREBASE_CREDENTIALS_JSON`.
   - Confirm `/api/health` returns `"status": "ok"`, `"firebase_configured": true`, and `"llm_configured": true`.

2. **Deploy the Frontend on Vercel:**
   - Import the repo on [Vercel](https://vercel.com), set **Root Directory** to `frontend`, and keep `frontend/vercel.json` for SPA route rewrites (`/* -> /index.html`).
   - Add `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api` and all `VITE_FIREBASE_*` keys in Vercel Environment Variables, then trigger a production build.

3. **Authorize Production Domains in Firebase:**
   - Open **Firebase Console → Authentication → Settings → Authorized domains** and add your `.vercel.app` (or custom) domain.

---

## 14. Future Enhancements

- **AI Feedback Form Generator:** Prompt-driven generation of tailored open-ended and structured workshop feedback forms with shareable links and instant ingestion into ZYRA.
- **Direct Spreadsheet & Form Connectors:** OAuth connectors for Google Sheets, Google Forms, and Microsoft Forms imports.
- **Role-Based Organization Workspaces (RBAC):** Multi-user team workspaces with *Admin*, *Organizer*, and *Viewer* permissions.
- **Automated Scheduled PDF Digests:** Recurring email delivery of executive summaries after multi-day workshops conclude.

---

## 15. Contribution Guidelines

Contributions are welcome! To keep the codebase clean and reliable:

1. **Fork** the repository and create a dedicated feature branch (`git checkout -b feature/your-feature-name`).
2. Keep changes focused and ensure no secrets (`.env`, Firebase service account JSON files, or API keys) are staged.
3. Verify both backend tests and frontend TypeScript builds pass before opening a Pull Request:
   ```powershell
   .\backend\.venv\Scripts\python.exe -m pytest backend\tests -v
   cd frontend; npm run build
   ```
4. Submit a Pull Request with a clear summary of your changes and screenshots for any UI updates.

---

## 16. License & Acknowledgements

### License
Distributed under the **MIT License**.

### Acknowledgements
- **Groq API (`qwen/qwen3.8-27b` & `allam-2-7b`)** for high-speed LLM reasoning, synthesis, and failover inference.
- **FastAPI, SQLAlchemy, Pandas, PyMuPDF, Scikit-Learn & ReportLab** powering the Python backend, 100K+ row vector NLP engine, and Unicode PDF reporting.
- **React, TypeScript, Vite, Tailwind CSS, Recharts & Framer Motion** powering the responsive Teal & Mint analytics interface.
- **Firebase Authentication, Vercel & Render** for identity management and global cloud hosting.
