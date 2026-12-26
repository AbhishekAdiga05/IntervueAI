# IntervueAI

**IntervueAI** is a full-stack AI technical interview practice platform built with **Next.js**, **FastAPI**, **LangChain**, **LangGraph**, **Groq**, **ChromaDB**, **ElevenLabs**, and **Neon (PostgreSQL + Auth)**.

It conducts realistic, multi-turn mock interviews tailored to a candidate's resume and target job description, supports two-way voice and text interaction, adapts question difficulty dynamically, evaluates answers across four concrete dimensions, and tracks performance trends over time.

---

## Screenshots

### Performance Analytics Dashboard (`/dashboard`)
![IntervueAI Overview Dashboard](docs/screenshots/dashboard.png)

### Document Preparation & Validation (`/setup`)
![IntervueAI Document Setup](docs/screenshots/setup.png)

### Interview Practice Setup (`/practice`)
![IntervueAI Practice Setup](docs/screenshots/practice.png)

---

## Key Features

- **Agentic RAG with LangGraph (`StateGraph`):** Uses a 4-node workflow (`retrieve` → `check_relevance` → conditional `retry_retrieve` capped at 1 retry → `generate`) on top of ChromaDB and local ONNX embeddings so interview questions stay grounded in relevant resume and job-description context.
- **Document Upload Validation & Mobile Support:** Validates that uploaded files are actual resumes and job descriptions (rejecting unrelated or duplicate documents), and supports extensionless/generic-MIME mobile uploads via magic-byte detection.
- **Multi-Turn Interviews with Memory:** Maintains per-session conversation history (`InterviewerWithMemory`) and tracks asked questions so follow-up questions stay contextual without repeating.
- **Two-Way Voice Mode (ElevenLabs TTS + STT):**
  - **AI Voice Questions:** Automatically speaks interviewer questions aloud using ElevenLabs (`eleven_flash_v2_5`) with per-question replay controls.
  - **Voice + Text Answers:** Record answers through your microphone and transcribe them with ElevenLabs Speech-to-Text (`scribe_v2`), or type directly.
- **4-Dimension Answer Evaluation & Adaptive Difficulty:** Uses LangChain + Pydantic structured output (`AnswerFeedback`) to score **Technical Accuracy**, **Relevance**, **Completeness**, and **Communication** (1–10), plus strengths and improvements. Difficulty (`easy` / `medium` / `hard`) adapts automatically based on the last two scores.
- **SQL & Python Performance Tracking (`/api/analytics`):** Computes average score, strongest area, weakest area, skill breakdown, and chronological score trends deterministically without an extra AI agent.
- **Authentication, Notifications & Persistence:** Supports **Neon Auth (Better Auth)** + **1-click Demo Login**, top-of-screen toast notifications, and **Neon PostgreSQL** with automatic local **SQLite** fallback.

---

## Architecture

```mermaid
flowchart LR
    U[Candidate] --> N[Next.js UI + Neon Auth]
    N -->|JSON / Multipart REST| F[FastAPI + Rate Limiter]
    F --> C[InterviewCoach Controller]
    C --> G_RAG[LangGraph Agentic RAG]
    G_RAG --> R[ChromaDB Retriever]
    G_RAG --> L[Interviewer Chain + Memory]
    C --> EV[4D Evaluator + Report Chains]
    L --> G[ChatGroq]
    EV --> G
    F --> E[ElevenLabs TTS & Scribe v2 STT]
    F --> D[(Neon PostgreSQL / SQLite)]
    D --> AN[SQL + Python Analytics]
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 16 (App Router, TypeScript), Geist & Geist Mono, `@neondatabase/auth` |
| **Backend** | FastAPI, Pydantic, `httpx`, `python-multipart` |
| **AI & RAG** | LangChain, LangGraph (`StateGraph`), Groq (`ChatGroq`), ChromaDB (local ONNX embeddings) |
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
| `GET` | `/api/analytics` | SQL + Python performance analytics (avg, strongest/weakest areas, trends) |
| `POST` | `/api/documents/parse` | Extract & validate text from uploaded Resume & Job Description |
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
