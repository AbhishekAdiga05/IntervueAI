from typing import Literal

from pydantic import BaseModel, Field

from backend.chains.evaluator import AnswerFeedback, InterviewReport


class StartInterviewRequest(BaseModel):
    position: str = Field(min_length=2, max_length=120)
    level: Literal["junior", "mid", "senior", "staff"] = "senior"
    interview_type: Literal["technical", "behavioral", "system_design"] = "technical"
    topics: list[str] = Field(min_length=1, max_length=10)
    job_description: str | None = Field(default=None, max_length=20_000)
    resume_text: str | None = Field(default=None, max_length=50_000)


class ParsedDocuments(BaseModel):
    resume_text: str
    job_description: str
    resume_filename: str
    job_description_filename: str


class EvidenceExcerpt(BaseModel):
    source: str
    content: str


class StartInterviewResponse(BaseModel):
    interview_id: str
    first_question: str
    evidence: list[EvidenceExcerpt]


class SubmitAnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=10_000)


class SubmitAnswerResponse(BaseModel):
    is_complete: bool
    feedback: AnswerFeedback
    next_question: str | None = None
    evidence: list[EvidenceExcerpt] = Field(default_factory=list)
    questions_remaining: int = 0
    report: InterviewReport | None = None


class HealthResponse(BaseModel):
    status: Literal["ok"]


class TranscriptionResponse(BaseModel):
    text: str
    language_code: str | None = None


class TextToSpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5_000)


class InterviewSummary(BaseModel):
    id: str
    position: str
    level: str
    interview_type: str
    question_count: int
    answered_count: int
    status: str
    created_at: str
    overall_score: int | None = None
    report: InterviewReport | None = None


class AreaScore(BaseModel):
    area: str
    average: float


class PerformanceTrendPoint(BaseModel):
    id: str
    position: str
    level: str
    interview_type: str
    created_at: str
    overall_score: int


class PerformanceAnalytics(BaseModel):
    total_sessions: int
    completed_sessions: int
    average_score: float | None = None
    strongest_area: AreaScore | None = None
    weakest_area: AreaScore | None = None
    area_scores: list[AreaScore] = Field(default_factory=list)
    trends: list[PerformanceTrendPoint] = Field(default_factory=list)
    history: list[InterviewSummary] = Field(default_factory=list)
