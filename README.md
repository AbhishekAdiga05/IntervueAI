# IntervueAI

IntervueAI is a small full-stack interview practice app. Next.js handles the chat interface, FastAPI exposes a few REST endpoints, and one Python controller runs the interview flow with LangChain and Groq.

## What it demonstrates

- Multi-turn interview history separated by interview ID.
- Structured answer feedback and scoring with Pydantic schemas.
- RAG over uploaded resumes and job descriptions: retrieve relevant excerpts from Chroma and show which source informed each question.
- Explainable difficulty adaptation: the last two scores set the next question's difficulty.
- SQLite records for interview questions, answers, feedback, and the final report.

## Architecture

```mermaid
flowchart LR
    U[Candidate] --> N[Next.js UI]
    N -->|JSON REST| F[FastAPI]
    F --> C[InterviewCoach]
    C --> H[Session history]
    C --> R[Chroma retriever]
    C --> L[LangChain chains]
    R --> L
    L --> G[ChatGroq]
    F --> D[(SQLite interview records)]
```

The controller owns the order of work: ask, evaluate, update difficulty, ask again, then report. The model handles language tasks; ordinary Python rules handle the interview state and score thresholds.

## Design choices

- **No autonomous agent loop:** this interview has a known sequence, so explicit Python methods make it easier to inspect, test, and explain.
- **Separation of concerns:** Next.js handles user interaction; FastAPI validates requests and returns typed responses; `InterviewCoach` owns the interview rules; small LangChain chains handle model tasks.
- **Reproducible overall score:** Python averages the answer scores. Groq writes the assessment and recommendation, but does not replace the computed number.
- **Inspectable RAG:** retrieved excerpts are attached to the question and saved with the interview turn, so candidates can see the source context.
- **Secrets stay on the backend:** the browser calls FastAPI and never receives the Groq key.

## Setup

Use Python 3.10+ and Node.js 20.9+.

1. Install Python dependencies and configure Groq:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r backend/requirements.txt
   if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
   # Add GROQ_API_KEY to backend/.env
   ```

2. Install the frontend dependencies:

   ```powershell
   cd frontend
   npm install
   Copy-Item .env.example .env.local
   cd ..
   ```

## Run locally

Open two terminals from the project root.

Terminal 1, API:

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8001
```

Terminal 2, web app:

```powershell
cd frontend
npm run dev
```

Open <http://localhost:3000>. Interactive API docs are at <http://127.0.0.1:8001/docs>.

Use the **Prepare** page to upload both documents before an interview, or paste a job description directly into the Practice form. Chroma uses a local embedding model and may download its model files the first time.

The **Prepare** page also accepts PDF, DOCX, TXT, and Markdown resumes and job descriptions (up to 10 MB each). The backend extracts their text temporarily; original files and full extracted text are not stored. Relevant excerpts are sent to Groq as model context and saved with their interview questions.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Check the API |
| `GET` | `/api/interviews` | List recent interview summaries and reports |
| `POST` | `/api/documents/parse` | Extract text from a resume and job description upload |
| `POST` | `/api/interviews` | Start an interview |
| `POST` | `/api/interviews/{id}/answers` | Score an answer and get the next step |
| `GET` | `/api/interviews/{id}` | Read saved turns and report |

## Data and state

Backend code, dependencies, tests, environment config, and local data live under `backend/`. SQLite stores interview details, turns, retrieved excerpts, feedback, and the report in `backend/data/intervueai.sqlite3`. The original job description is not stored. Active LangChain history lives in API-process memory; saved interview records remain available after an API restart, but an interrupted interview cannot currently resume.

## Tests

Run the controller and API tests without making Groq calls:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v
```

## Current demo limits

SQLite keeps the interview record, but active conversation objects live in the single FastAPI process. Saved interviews remain viewable after a restart; an unfinished interview cannot resume yet. Authentication, rate limiting, and multi-worker session storage are also outside this local portfolio demo.
