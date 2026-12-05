"""FastAPI boundary for the interview coach service."""

import os
import time
import uuid
import tempfile
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend import repository
from backend.schemas import (
    HealthResponse,
    InterviewSummary,
    ParsedDocuments,
    StartInterviewRequest,
    StartInterviewResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    TextToSpeechRequest,
    TranscriptionResponse,
)
from backend.interview_coach import InterviewCoach
from backend.rag.loader import load_job_description


BACKEND_DIR = Path(__file__).resolve().parent
_active_coaches: dict[str, InterviewCoach] = {}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_AUDIO_BYTES = 25 * 1024 * 1024
MAX_EXTRACTED_CHARS = 50_000
SUPPORTED_DOCUMENT_TYPES = {".pdf", ".docx", ".txt", ".md", ".text"}
DOCUMENT_MIME_TO_SUFFIX = {
    "application/pdf": ".pdf",
    "application/x-pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "text/plain": ".txt",
    "text/markdown": ".md",
    "text/x-markdown": ".md",
}
SUPPORTED_AUDIO_TYPES = {".webm", ".wav", ".mp3", ".m4a", ".ogg", ".mp4", ".flac"}
ELEVENLABS_STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"
ELEVENLABS_TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech"
DEFAULT_ELEVENLABS_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"


def _provider_error_message(error: Exception, action: str) -> str:
    """Turn common Groq network failures into steps a local user can take."""
    error_text = str(error)
    if "WinError 10013" in error_text or "access a socket" in error_text.lower():
        return (
            f"Could not {action}: this process cannot open an outbound connection to Groq "
            "(Windows WinError 10013). Allow Python through Windows Firewall or your VPN/security "
            "software, then restart the API. The request did not reach Groq."
        )
    if "APIConnectionError" in type(error).__name__ or "ConnectError" in type(error).__name__:
        return (
            f"Could not {action}: could not connect to Groq. Check your internet connection, "
            "proxy/VPN, and outbound HTTPS access, then try again."
        )
    return f"Could not {action}: {error}"


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_dotenv(BACKEND_DIR / ".env")
    repository.initialize_database()
    yield


app = FastAPI(
    title="IntervueAI API",
    description="Interview practice powered by LangChain, Groq, and optional job-description RAG.",
    version="1.0.0",
    lifespan=lifespan,
)
_default_origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
_extra_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=[*_default_origins, *_extra_origins],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization", "Accept"],
)

_RATE_WINDOW_SECONDS = 60.0
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_lock = Lock()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    return request.client.host if request.client else "unknown"


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    if request.method != "OPTIONS":
        is_ai_write = request.method == "POST"
        limit = int(os.getenv("RATE_LIMIT_PER_MINUTE", "20")) if is_ai_write else 60
        bucket_key = f"{_client_ip(request)}:{'ai' if is_ai_write else 'read'}"
        now = time.monotonic()

        with _rate_lock:
            timestamps = _rate_buckets[bucket_key]
            while timestamps and now - timestamps[0] >= _RATE_WINDOW_SECONDS:
                timestamps.popleft()
            if len(timestamps) >= limit:
                retry_after = max(1, int(_RATE_WINDOW_SECONDS - (now - timestamps[0])))
                return Response(
                    content='{"detail":"Too many requests. Please wait a moment and try again."}',
                    status_code=429,
                    media_type="application/json",
                    headers={"Retry-After": str(retry_after)},
                )
            timestamps.append(now)

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/api/interviews", response_model=list[InterviewSummary])
def list_interviews(limit: int = 50) -> list[InterviewSummary]:
    return [
        InterviewSummary(**interview)
        for interview in repository.list_interviews(limit=max(1, min(limit, 100)))
    ]


async def _extract_upload(
    upload: UploadFile, label: str, max_extracted_chars: int
) -> tuple[str, str]:
    filename = Path(upload.filename or "").name
    suffix = Path(filename).suffix.lower()
    content_type = (upload.content_type or "").split(";")[0].strip().lower()
    if suffix not in SUPPORTED_DOCUMENT_TYPES:
        mapped_suffix = DOCUMENT_MIME_TO_SUFFIX.get(content_type, "")
        if mapped_suffix:
            suffix = mapped_suffix
            if not filename:
                filename = f"{label.lower().replace(' ', '-')}{suffix}"
        else:
            raise HTTPException(
                status_code=400,
                detail=f"{label} must be a PDF, DOCX, TXT, or Markdown file.",
            )
    contents = await upload.read(MAX_UPLOAD_BYTES + 1)
    if not contents:
        raise HTTPException(status_code=400, detail=f"{label} file is empty.")
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"{label} must be smaller than 10 MB.")

    try:
        with tempfile.TemporaryDirectory(
            prefix="intervueai-", ignore_cleanup_errors=True
        ) as temp_dir:
            path = Path(temp_dir) / f"{label.lower().replace(' ', '-')}{suffix}"
            path.write_bytes(contents)
            documents = load_job_description(str(path))
        extracted = "\n\n".join(doc.page_content.strip() for doc in documents if doc.page_content.strip())
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Could not read the {label.lower()} file. Check that it is a valid, text-readable document.",
        ) from error

    if not extracted:
        raise HTTPException(
            status_code=400,
            detail=f"No text could be extracted from the {label.lower()}. Try a text-based PDF or DOCX.",
        )
    if len(extracted) > max_extracted_chars:
        extracted = extracted[:max_extracted_chars]
    return filename, extracted


@app.post("/api/documents/parse", response_model=ParsedDocuments)
async def parse_documents(
    resume: UploadFile = File(...),
    job_description: UploadFile = File(...),
) -> ParsedDocuments:
    resume_filename, resume_text = await _extract_upload(
        resume, "Resume", MAX_EXTRACTED_CHARS
    )
    jd_filename, jd_text = await _extract_upload(
        job_description, "Job description", 20_000
    )
    return ParsedDocuments(
        resume_text=resume_text,
        job_description=jd_text,
        resume_filename=resume_filename,
        job_description_filename=jd_filename,
    )


def _get_elevenlabs_api_key() -> str:
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key or api_key.startswith("replace-with-"):
        raise HTTPException(
            status_code=503,
            detail="ElevenLabs API key is not configured. Add ELEVENLABS_API_KEY to backend/.env and restart the API.",
        )
    return api_key


def _elevenlabs_error_detail(response: httpx.Response, action: str) -> str:
    if response.status_code == 401:
        return "Invalid ElevenLabs API key. Check ELEVENLABS_API_KEY in backend/.env."
    if response.status_code == 429:
        return "ElevenLabs rate limit reached. Please wait a moment and try again."
    detail = f"ElevenLabs {action} failed ({response.status_code})."
    try:
        err_body = response.json()
        err_detail = err_body.get("detail")
        if isinstance(err_detail, dict) and err_detail.get("message"):
            return str(err_detail["message"])
        if isinstance(err_detail, str) and err_detail:
            return err_detail
    except Exception:
        pass
    return detail


@app.post("/api/speech-to-text", response_model=TranscriptionResponse)
async def speech_to_text(audio: UploadFile = File(...)) -> TranscriptionResponse:
    """Transcribe recorded candidate audio with ElevenLabs scribe_v2."""
    api_key = _get_elevenlabs_api_key()

    filename = Path(audio.filename or "recording.webm").name or "recording.webm"
    suffix = Path(filename).suffix.lower()
    content_type = (audio.content_type or "").split(";")[0].strip().lower()
    if suffix and suffix not in SUPPORTED_AUDIO_TYPES and not content_type.startswith("audio/"):
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format. Please record or upload WEBM, WAV, MP3, M4A, OGG, MP4, or FLAC.",
        )

    contents = await audio.read(MAX_AUDIO_BYTES + 1)
    if not contents:
        raise HTTPException(status_code=400, detail="Recorded audio is empty.")
    if len(contents) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio recording must be smaller than 25 MB.")

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(
                ELEVENLABS_STT_URL,
                headers={"xi-api-key": api_key},
                data={"model_id": "scribe_v2"},
                files={"file": (filename, contents, content_type or "audio/webm")},
            )
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail="Speech-to-text request timed out. Please try a shorter recording.",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Could not connect to ElevenLabs Speech-to-Text: {error}",
        ) from error

    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=_elevenlabs_error_detail(response, "transcription"))

    payload = response.json()
    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(
            status_code=422,
            detail="No speech was detected in the recording. Please try speaking closer to your microphone.",
        )

    return TranscriptionResponse(
        text=text,
        language_code=payload.get("language_code"),
    )


@app.post("/api/text-to-speech")
async def text_to_speech(request: TextToSpeechRequest) -> Response:
    """Synthesize AI interviewer question audio with ElevenLabs TTS."""
    api_key = _get_elevenlabs_api_key()
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "").strip() or DEFAULT_ELEVENLABS_VOICE_ID
    clean_text = request.text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Text must not be empty.")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{ELEVENLABS_TTS_URL}/{voice_id}",
                headers={
                    "xi-api-key": api_key,
                    "Accept": "audio/mpeg",
                },
                json={
                    "text": clean_text,
                    "model_id": "eleven_flash_v2_5",
                },
            )
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail="Text-to-speech request timed out.",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Could not connect to ElevenLabs Text-to-Speech: {error}",
        ) from error

    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=_elevenlabs_error_detail(response, "text-to-speech"))

    return Response(content=response.content, media_type="audio/mpeg")


@app.post("/api/interviews", response_model=StartInterviewResponse)
def start_interview(request: StartInterviewRequest) -> StartInterviewResponse:
    interview_id = str(uuid.uuid4())
    try:
        coach = InterviewCoach(
            job_description=request.job_description,
            resume_text=request.resume_text,
            interview_type=request.interview_type,
            level=request.level,
            position=request.position,
        )
        question = coach.start_interview(interview_id, request.topics)
        evidence = coach.get_current_evidence(interview_id)
        repository.create_interview(
            interview_id,
            request.position,
            request.level,
            request.interview_type,
            len(request.topics),
        )
        repository.add_question(interview_id, 1, question, evidence)
    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=_provider_error_message(error, "start interview"),
        ) from error

    _active_coaches[interview_id] = coach
    return StartInterviewResponse(
        interview_id=interview_id,
        first_question=question,
        evidence=evidence,
    )


@app.post(
    "/api/interviews/{interview_id}/answers",
    response_model=SubmitAnswerResponse,
)
def submit_answer(
    interview_id: str, request: SubmitAnswerRequest
) -> SubmitAnswerResponse:
    coach = _active_coaches.get(interview_id)
    interview = repository.get_interview(interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    if coach is None:
        raise HTTPException(
            status_code=409,
            detail="This interview is saved but no longer active. Start a new interview.",
        )

    question_number = len(interview["turns"])
    try:
        result = coach.submit_answer(interview_id, request.answer)
        repository.save_answer(
            interview_id,
            question_number,
            request.answer.strip(),
            result["feedback"].model_dump(),
        )
        report = None
        evidence = result.get("evidence", [])
        if result["is_complete"]:
            report = coach.generate_report(interview_id)
            repository.save_report(interview_id, report.model_dump())
            _active_coaches.pop(interview_id, None)
        else:
            repository.add_question(
                interview_id,
                question_number + 1,
                result["next_question"],
                evidence,
            )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=_provider_error_message(error, "process answer"),
        ) from error

    return SubmitAnswerResponse(
        is_complete=result["is_complete"],
        feedback=result["feedback"],
        next_question=result.get("next_question"),
        evidence=evidence,
        questions_remaining=result.get("questions_remaining", 0),
        report=report,
    )


@app.get("/api/interviews/{interview_id}")
def interview_details(interview_id: str) -> dict:
    interview = repository.get_interview(interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    return interview


@app.delete("/api/interviews/{interview_id}")
def remove_interview(interview_id: str) -> dict:
    _active_coaches.pop(interview_id, None)
    if not repository.delete_interview(interview_id):
        raise HTTPException(status_code=404, detail="Interview not found")
    return {"deleted": True}
