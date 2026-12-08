# ZYRA — Global Hosting & Production Deployment Guide

ZYRA is ready for global cloud deployment (`render.yaml`, `backend/Dockerfile`, `frontend/vercel.json`, Postgres support, HTTPS cross-origin `SameSite=None; Secure` cookies, Linux Unicode Noto/DejaVu fonts for multilingual PDFs, and automatic dev-bypass disabling when `APP_ENV=production`).

---

## Architecture for Global Deployment
- **Frontend:** React + Vite static SPA deployed on **Vercel**, **Netlify**, or **Render Static Site** (`frontend/vercel.json` handles SPA routing).
- **Backend:** FastAPI + Uvicorn Docker container (`backend/Dockerfile`) deployed on **Render**, **Railway**, or **Fly.io** (`render.yaml` pre-configures both services + `/data` persistent storage).
- **Database:** PostgreSQL (`postgresql://...` — normalized automatically by `Settings.resolved_database_url` to `postgresql+psycopg://...`) via Neon, Supabase, or Render Postgres.
- **Auth & AI:** Firebase Auth (Email/Password + Real Inbox Email Verification) + Groq (`qwen/qwen3.8-27b`, plus optional `LLM_SECONDARY_MODEL`).

---

## Option A: Deploy Everything with One Blueprint on Render (`render.yaml`)
1. Push your project folder to a **GitHub repository** (make sure `.env` and `firebase-credentials/*.json` are **NOT** committed — `.env` is secret).
2. Open [Render Dashboard](https://dashboard.render.com) → **New +** → **Blueprint** and connect your repository.
3. Render reads `render.yaml` and creates `zyra-backend` (Docker + 5 GB persistent disk at `/data`) and `zyra-frontend` (Static Site).
4. Fill in the prompt-required secrets/URLs in Render Environment Variables:

### Required Backend Env Vars (`zyra-backend`)
- `APP_ENV=production`
- `DEBUG=false`
- `SECRET_KEY=<generate long random string>`
- `DATABASE_URL=<your PostgreSQL connection string from Render/Neon/Supabase>`
- `CORS_ORIGINS=https://your-frontend-domain.vercel.app,https://your-zyra-frontend.onrender.com`
- `LLM_PROVIDER=groq`
- `LLM_BASE_URL=https://api.groq.com/openai/v1`
- `LLM_API_KEY=<your Groq or OpenAI-compatible API key>`
- `LLM_MODEL=qwen/qwen3.8-27b`
- `FIREBASE_PROJECT_ID=workshop-feedback-analyzer`
- `FIREBASE_CREDENTIALS_JSON=<paste single-line JSON contents of firebase-service-account.json>`
- `ALLOW_DEV_AUTH_BYPASS=false`

### Required Frontend Env Vars (`zyra-frontend` or Vercel)
- `VITE_API_BASE_URL=https://your-zyra-backend.onrender.com/api`
- `VITE_FIREBASE_API_KEY=...`
- `VITE_FIREBASE_AUTH_DOMAIN=...`
- `VITE_FIREBASE_PROJECT_ID=...`
- `VITE_FIREBASE_STORAGE_BUCKET=...`
- `VITE_FIREBASE_MESSAGING_SENDER_ID=...`
- `VITE_FIREBASE_APP_ID=...`

---

## Mandatory Firebase Console Step After Going Live
In **Firebase Console → Authentication → Settings → Authorized domains**, add your deployed frontend domain (for example `your-app.vercel.app` or `zyra-frontend.onrender.com`), otherwise Firebase sign-in will reject requests from the live URL.
