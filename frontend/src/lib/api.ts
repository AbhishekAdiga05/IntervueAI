export type Evidence = { source: string; content: string };

export type Feedback = {
  score: number;
  technical_accuracy?: number;
  relevance?: number;
  completeness?: number;
  communication_score?: number;
  understanding: string;
  communication: string;
  strengths: string[];
  improvements: string[];
  follow_up_question?: string | null;
};

export type Report = {
  overall_score: number;
  recommendation: string;
  summary: string;
  technical_skills: number;
  communication_skills: number;
  problem_solving: number;
  strengths: string[];
  areas_to_improve: string[];
  suggested_topics_to_study: string[];
};

export type InterviewSummary = {
  id: string;
  position: string;
  level: string;
  interview_type: string;
  question_count: number;
  answered_count: number;
  status: string;
  created_at: string;
  overall_score: number | null;
  report: Report | null;
};

export type AreaScore = {
  area: string;
  average: number;
};

export type PerformanceTrendPoint = {
  id: string;
  position: string;
  level: string;
  interview_type: string;
  created_at: string;
  overall_score: number;
};

export type PerformanceAnalytics = {
  total_sessions: number;
  completed_sessions: number;
  average_score: number | null;
  strongest_area: AreaScore | null;
  weakest_area: AreaScore | null;
  area_scores: AreaScore[];
  trends: PerformanceTrendPoint[];
  history: InterviewSummary[];
};

export type StartResponse = {
  interview_id: string;
  first_question: string;
  evidence: Evidence[];
};

export type TranscriptionResponse = {
  text: string;
  language_code?: string | null;
};

export type ParsedDocuments = {
  resume_text: string;
  job_description: string;
  resume_filename: string;
  job_description_filename: string;
};

export type AnswerResponse = {
  is_complete: boolean;
  feedback: Feedback;
  next_question?: string | null;
  evidence: Evidence[];
  questions_remaining: number;
  report?: Report | null;
};

function resolveApiUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_URL;
  if (typeof window === "undefined") {
    return configured ?? "http://127.0.0.1:8001/api";
  }
  const browserFallback = `${window.location.protocol}//${window.location.hostname}:8001/api`;
  if (!configured) {
    return browserFallback;
  }
  // If .env.local sets 127.0.0.1/localhost, swap to the current host so mobile LAN devices work.
  try {
    const parsed = new URL(configured);
    const isLocalHost = parsed.hostname === "127.0.0.1" || parsed.hostname === "localhost";
    const browserIsLocal =
      window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost";
    if (isLocalHost && !browserIsLocal) {
      parsed.hostname = window.location.hostname;
      return parsed.toString().replace(/\/$/, "");
    }
  } catch {
    return browserFallback;
  }
  return configured;
}

export const API_URL = resolveApiUrl();

export const API_DOCS_URL = API_URL.replace(/\/api\/?$/, "/docs");

export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: { "Content-Type": "application/json", ...options?.headers },
    });
  } catch {
    throw new Error("Cannot reach the API. Start FastAPI on port 8001.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail ?? `Request failed (${response.status})`);
  return body as T;
}

export async function parseDocuments(resume: File, jobDescription: File): Promise<ParsedDocuments> {
  const form = new FormData();
  form.append("resume", resume);
  form.append("job_description", jobDescription);
  let response: Response;
  try {
    response = await fetch(`${API_URL}/documents/parse`, { method: "POST", body: form });
  } catch {
    throw new Error("Cannot reach the API. Start FastAPI on port 8001.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail ?? `Document upload failed (${response.status})`);
  return body as ParsedDocuments;
}

export async function transcribeAudio(
  audioBlob: Blob,
  filename = "recording.webm"
): Promise<TranscriptionResponse> {
  const formData = new FormData();
  formData.append("audio", audioBlob, filename);

  let response: Response;
  try {
    response = await fetch(`${API_URL}/speech-to-text`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new Error("Cannot reach the API. Start FastAPI on port 8001.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail ?? `Transcription failed (${response.status})`);
  return body as TranscriptionResponse;
}

export async function synthesizeSpeech(text: string): Promise<Blob> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/text-to-speech`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
  } catch {
    throw new Error("Cannot reach the API. Start FastAPI on port 8001.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Text-to-speech failed (${response.status})`);
  }
  return response.blob();
}

export async function deleteInterview(id: string): Promise<void> {
  await request<{ deleted: boolean }>(`/interviews/${id}`, { method: "DELETE" });
}

export function formatDate(value: string) {
  const normalized = value.includes("T") ? value : value.replace(" ", "T");
  const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(normalized);
  const date = new Date(hasTimezone ? normalized : `${normalized}Z`);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric" }).format(date);
}
