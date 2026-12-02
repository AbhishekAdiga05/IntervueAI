# IntervueAI

**IntervueAI** is a full-stack AI technical interview practice platform built with **Next.js**, **FastAPI**, **LangChain**, **Groq**, **ChromaDB**, **ElevenLabs**, and **Neon (PostgreSQL + Auth)**.

It conducts realistic, multi-turn mock interviews tailored to a candidate's resume and target job description, supports two-way voice and text interaction, adapts question difficulty dynamically, and generates structured scorecards.

---

## Key Features

- **Multi-Turn Interviews with Memory:** Maintains per-session conversation history (`InterviewerWithMemory`) and tracks asked questions so follow-up questions stay contextual without repeating.
- **Inspectable RAG (Resume + Job Description):** Upload PDF, DOCX, TXT, or Markdown files in `/setup` (or paste a job description in `/practice`). ChromaDB retrieves relevant excerpts per topic and displays the exact evidence used behind each question.
- **Two-Way Voice Mode (ElevenLabs TTS + STT):**
  - **AI Voice Questions:** Automatically speaks interviewer questions aloud using ElevenLabs (`eleven_flash_v2_5`) with per-question replay controls.
  - **Voice + Text Answers:** Record answers through your microphone and transcribe them with ElevenLabs Speech-to-Text (`scribe_v2`), or type directly.
- **Explainable Difficulty Adaptation:** Starts at `medium` difficulty and adjusts (`easy` / `medium` / `hard`) deterministically in Python based on the average of the last two answer scores.
- **Structured Feedback & Reproducible Reports:** Every answer receives typed Pydantic feedback (`score`, `understanding`, `communication`, `strengths`, `improvements`). Final `overall_score` is computed deterministically in Python alongside skill breakdowns and study topics.
- **Authentication + Instant Demo Mode:** Supports real **Neon Auth (Better Auth)** email/password accounts alongside a **1-click Demo Login**.
- **Cloud-Ready Persistence & Security:** Uses **Neon PostgreSQL** when `DATABASE_URL` is configured (with automatic local **SQLite** fallback), plus IP-based sliding-window rate limiting and security headers.

---

## Architecture

```mermaid
flowchart LR
    U[Candidate] --> N[Next.js UI + Neon Auth]
    N -->|JSON / Multipart REST| F[FastAPI + Rate Limiter]
    F --> C[InterviewCoach Controller]
    C --> H[Session Memory]
    C --> R[ChromaDB Retriever]
    C --> L[LangChain Chains]
    R --> L
    L --> G[ChatGroq]
    F --> E[ElevenLabs TTS & Scribe v2 STT]
    F --> D[(Neon PostgreSQL / SQLite)]
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 16 (App Router, TypeScript), Geist & Geist Mono, `@neondatabase/auth` |
| **Backend** | FastAPI, Pydantic, `httpx`, `python-multipart` |
| **AI & RAG** | LangChain, Groq (`ChatGroq`), ChromaDB (local ONNX embeddings) |
| **Voice** | ElevenLabs TTS (`eleven_flash_v2_5`) & STT (`scribe_v2`) |
| **Database & Auth** | Neon PostgreSQL (`psycopg`), SQLite (local fallback), Neon Auth (Better Auth) |

---

## Local Setup

Use **Python 3.10+** and **Node.js 20.9+**.

### 1. Backend Setup
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
```

Edit `backend/.env` and add your keys:
```env
GROQ_API_KEY=your-groq-api-key
ELEVENLABS_API_KEY=your-elevenlabs-api-key
ELEVENLABS_VOICE_ID=JBFqnCBsd6RMkjVDRZzb
# Optional: set for Neon PostgreSQL (omit to use local SQLite)
# DATABASE_URL=postgresql://user:password@host/neondb?sslmode=require
```

### 2. Frontend Setup
```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
```

Edit `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8001/api
NEON_AUTH_BASE_URL=https://your-neon-auth-url.neon.tech/neondb/auth
NEON_AUTH_COOKIE_SECRET=replace-with-32-char-random-secret
```

---

## Running Locally

Open two terminals from the project root:

**Terminal 1 — FastAPI Backend:**
```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8001
```

**Terminal 2 — Next.js Frontend:**
```powershell
cd frontend
npm run dev
```

- **App:** <http://localhost:3000>
- **API Docs (Swagger):** <http://127.0.0.1:8001/docs>

---

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/documents/parse` | Extract text from uploaded Resume & Job Description |
| `GET` | `/api/interviews` | List recent interview summaries and reports |
| `POST` | `/api/interviews` | Start a new interview session (with optional RAG context) |
| `POST` | `/api/interviews/{id}/answers` | Evaluate an answer and get feedback / next question / report |
| `GET` | `/api/interviews/{id}` | Fetch saved interview turns and report |
| `DELETE` | `/api/interviews/{id}` | Delete an interview session and its turns |
| `POST` | `/api/text-to-speech` | Synthesize interviewer question audio (`audio/mpeg`) |
| `POST` | `/api/speech-to-text` | Transcribe recorded candidate audio (`scribe_v2`) |

---

## Deployment

- **Database & Auth:** Create a **Neon** project for PostgreSQL (`DATABASE_URL`) and enable **Neon Auth** (`NEON_AUTH_BASE_URL`).
- **Backend (Render / Railway):**
  - Root directory: `.`
  - Build command: `pip install -r backend/requirements.txt`
  - Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
  - Env vars: `GROQ_API_KEY`, `ELEVENLABS_API_KEY`, `DATABASE_URL`, `ALLOWED_ORIGINS` (your Vercel URL)
- **Frontend (Vercel):**
  - Root directory: `frontend`
  - Env vars: `NEXT_PUBLIC_API_URL`, `NEON_AUTH_BASE_URL`, `NEON_AUTH_COOKIE_SECRET`
