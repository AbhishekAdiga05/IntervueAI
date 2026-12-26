"use client";

import Link from "next/link";
import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import { useToast } from "@/components/toast";
import {
  AnswerResponse,
  Evidence,
  Feedback,
  Report,
  request,
  StartResponse,
  synthesizeSpeech,
  transcribeAudio,
} from "@/lib/api";

type Message = {
  role: "assistant" | "candidate";
  content: string;
  feedback?: Feedback;
  evidence?: Evidence[];
};

type PreparedSetup = {
  position: string;
  level: string;
  interview_type: string;
  question_count: number;
  resume_text: string;
  job_description: string;
  resume_filename: string;
  job_description_filename: string;
};

const TOPICS = [
  "core skills",
  "problem solving",
  "system design",
  "testing and reliability",
  "performance and scalability",
  "data modeling",
  "security",
  "debugging",
  "communication and collaboration",
  "project experience",
];

const STYLES = [
  { id: "technical", label: "Technical", hint: "Skills & concepts" },
  { id: "behavioral", label: "Behavioral", hint: "Experience & impact" },
  { id: "system_design", label: "System design", hint: "Architecture & tradeoffs" },
];

const ROLE_PRESETS = [
  "GenAI Engineer",
  "Frontend Engineer",
  "Backend Engineer",
  "Full-Stack Engineer",
];

export default function PracticePage() {
  const toast = useToast();
  const [position, setPosition] = useState("GenAI Engineer");
  const [level, setLevel] = useState("junior");
  const [interviewType, setInterviewType] = useState("technical");
  const [questionCount, setQuestionCount] = useState(5);
  const [jobDescription, setJobDescription] = useState("");
  const [resumeText, setResumeText] = useState("");
  const [preparedFiles, setPreparedFiles] = useState<{ resume: string; jobDescription: string } | null>(null);
  const [interviewId, setInterviewId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [remaining, setRemaining] = useState(0);
  const [micSupported, setMicSupported] = useState(false);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [voiceStatus, setVoiceStatus] = useState("");
  const [voiceRepliesEnabled, setVoiceRepliesEnabled] = useState(true);
  const [speakingIndex, setSpeakingIndex] = useState<number | null>(null);
  const [ttsLoadingIndex, setTtsLoadingIndex] = useState<number | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const ttsCacheRef = useRef<Map<string, Blob>>(new Map());

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  function stopMicStream() {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
    mediaStreamRef.current = null;
  }

  function stopPlayback() {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.onended = null;
      audioRef.current.onerror = null;
      audioRef.current = null;
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
    setSpeakingIndex(null);
  }

  async function speakMessage(index: number, text: string) {
    if (speakingIndex === index) {
      stopPlayback();
      return;
    }
    stopPlayback();
    setTtsLoadingIndex(index);
    try {
      const cacheKey = text.trim();
      let blob = ttsCacheRef.current.get(cacheKey);
      if (!blob) {
        blob = await synthesizeSpeech(text);
        ttsCacheRef.current.set(cacheKey, blob);
      }
      const url = URL.createObjectURL(blob);
      audioUrlRef.current = url;
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => stopPlayback();
      audio.onerror = () => {
        stopPlayback();
        setVoiceStatus("Could not play question audio.");
      };
      setSpeakingIndex(index);
      await audio.play();
    } catch (cause) {
      stopPlayback();
      const message = cause instanceof Error ? cause.message : "Could not play question audio.";
      const isAutoplayBlocked =
        (cause instanceof DOMException && cause.name === "NotAllowedError") ||
        message.toLowerCase().includes("interact") ||
        message.toLowerCase().includes("autoplay");
      if (isAutoplayBlocked) {
        setVoiceStatus("Tap Listen on the question to hear it aloud.");
      } else {
        setVoiceStatus(message);
      }
    } finally {
      setTtsLoadingIndex((current) => (current === index ? null : current));
    }
  }

  useEffect(() => {
    const supported =
      typeof window !== "undefined" &&
      typeof MediaRecorder !== "undefined" &&
      !!navigator.mediaDevices?.getUserMedia;
    setMicSupported(supported);

    return () => {
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
        mediaRecorderRef.current.onstop = null;
        mediaRecorderRef.current.stop();
      }
      stopMicStream();
      stopPlayback();
    };
  }, []);

  async function toggleVoiceInput() {
    if (!micSupported) {
      setVoiceStatus("Microphone recording is unavailable in this browser. You can still type your answer.");
      return;
    }

    if (recording) {
      const recorder = mediaRecorderRef.current;
      if (recorder && recorder.state !== "inactive") {
        recorder.stop();
      }
      setRecording(false);
      return;
    }

    try {
      stopPlayback();
      setVoiceStatus("");
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      audioChunksRef.current = [];

      const preferredTypes = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"];
      const mimeType =
        typeof MediaRecorder.isTypeSupported === "function"
          ? preferredTypes.find((type) => MediaRecorder.isTypeSupported(type))
          : undefined;
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        stopMicStream();
        const chunks = audioChunksRef.current;
        audioChunksRef.current = [];
        const actualType = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(chunks, { type: actualType });

        if (!blob.size) {
          setVoiceStatus("No audio was captured. Try recording again or type your answer.");
          return;
        }

        const ext = actualType.includes("mp4") ? "mp4" : actualType.includes("ogg") ? "ogg" : "webm";
        setTranscribing(true);
        setVoiceStatus("Transcribing with ElevenLabs Scribe v2…");
        try {
          const result = await transcribeAudio(blob, `recording.${ext}`);
          if (result.text.trim()) {
            setAnswer((current) => [current.trim(), result.text.trim()].filter(Boolean).join(" "));
            setVoiceStatus("Transcribed. Review your answer before sending.");
          } else {
            setVoiceStatus("No speech was detected. Try again or type your answer.");
          }
        } catch (cause) {
          setVoiceStatus(
            cause instanceof Error
              ? cause.message
              : "Could not transcribe audio. You can still type your answer."
          );
        } finally {
          setTranscribing(false);
        }
      };

      recorder.onerror = () => {
        stopMicStream();
        setRecording(false);
        setVoiceStatus("Recording failed. Check your microphone or type your answer.");
      };

      mediaRecorderRef.current = recorder;
      setRecordingSeconds(0);
      recorder.start();
      setRecording(true);
      setVoiceStatus("Recording… speak clearly, then click Stop recording.");
      timerRef.current = window.setInterval(() => {
        setRecordingSeconds((seconds) => seconds + 1);
      }, 1000);
    } catch (cause) {
      stopMicStream();
      setRecording(false);
      const errName = cause instanceof DOMException ? cause.name : "";
      if (errName === "NotAllowedError" || errName === "PermissionDeniedError") {
        setVoiceStatus("Microphone access was blocked. Allow it in your browser settings or type your answer.");
      } else if (errName === "NotFoundError" || errName === "DevicesNotFoundError") {
        setVoiceStatus("No microphone was found. Connect a microphone or type your answer.");
      } else {
        setVoiceStatus("Could not start microphone recording. Check permissions or type your answer.");
      }
    }
  }

  async function startInterview(event?: FormEvent<HTMLFormElement>, prepared?: PreparedSetup) {
    event?.preventDefault();
    const setup = prepared ?? {
      position,
      level,
      interview_type: interviewType,
      question_count: questionCount,
      resume_text: resumeText,
      job_description: jobDescription,
    };
    setBusy(true);
    setError("");
    setReport(null);
    setMessages([]);
    setInterviewId(null);
    if (prepared) {
      setPosition(prepared.position);
      setLevel(prepared.level);
      setInterviewType(prepared.interview_type);
      setQuestionCount(prepared.question_count);
      setJobDescription(prepared.job_description);
      setResumeText(prepared.resume_text);
      setPreparedFiles({ resume: prepared.resume_filename, jobDescription: prepared.job_description_filename });
    }
    try {
      const result = await request<StartResponse>("/interviews", {
        method: "POST",
        body: JSON.stringify({
          position: setup.position,
          level: setup.level,
          interview_type: setup.interview_type,
          topics: TOPICS.slice(0, setup.question_count),
          job_description: setup.job_description.trim() || null,
          resume_text: setup.resume_text.trim() || null,
        }),
      });
      setPosition(setup.position);
      setLevel(setup.level);
      setInterviewType(setup.interview_type);
      setQuestionCount(setup.question_count);
      setJobDescription(setup.job_description);
      setResumeText(setup.resume_text);
      if (prepared) {
        setPreparedFiles({ resume: prepared.resume_filename, jobDescription: prepared.job_description_filename });
        window.sessionStorage.removeItem("intervueai_practice_setup");
      }
      stopPlayback();
      ttsCacheRef.current.clear();
      setInterviewId(result.interview_id);
      setRemaining(setup.question_count);
      setMessages([
        { role: "assistant", content: result.first_question, evidence: result.evidence },
      ]);
      if (voiceRepliesEnabled) {
        void speakMessage(0, result.first_question);
      }
      toast.success("Interview started.");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Could not start interview.";
      setError(message);
      toast.error(message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    let stored: string | null = null;
    try {
      stored = window.sessionStorage.getItem("intervueai_practice_setup");
    } catch {
      return;
    }
    if (!stored) return;
    try {
      const prepared = JSON.parse(stored) as PreparedSetup;
      if (!prepared.resume_text || !prepared.job_description || !prepared.question_count) {
        throw new Error("The uploaded document setup is incomplete.");
      }
      setError("");
      try {
        window.sessionStorage.removeItem("intervueai_practice_setup");
      } catch {
        // Ignore storage errors
      }
      void startInterview(undefined, prepared);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load the uploaded documents.");
      try {
        window.sessionStorage.removeItem("intervueai_practice_setup");
      } catch {
        // Ignore storage errors
      }
    }
    // Consume a single handoff from the document setup page.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function sendCurrentAnswer() {
    const cleanAnswer = answer.trim();
    if (!interviewId || !cleanAnswer || busy || recording || transcribing) return;
    setVoiceStatus("");
    setAnswer("");
    setError("");
    setMessages((current) => [...current, { role: "candidate", content: cleanAnswer }]);
    setBusy(true);
    try {
      const result = await request<AnswerResponse>(`/interviews/${interviewId}/answers`, {
        method: "POST",
        body: JSON.stringify({ answer: cleanAnswer }),
      });
      setRemaining(result.questions_remaining);
      if (result.is_complete) {
        setReport(result.report ?? null);
        setMessages((current) => [
          ...current,
          {
            role: "assistant",
            content: "That completes this session. Your feedback is ready below.",
            feedback: result.feedback,
          },
        ]);
        toast.success("Interview completed! Your report is ready.");
      } else if (result.next_question) {
        const nextIndex = messages.length + 1;
        setMessages((current) => [
          ...current,
          {
            role: "assistant",
            content: result.next_question!,
            feedback: result.feedback,
            evidence: result.evidence,
          },
        ]);
        if (voiceRepliesEnabled) {
          void speakMessage(nextIndex, result.next_question);
        }
      }
    } catch (cause) {
      setMessages((current) =>
        current.length && current[current.length - 1].role === "candidate" && current[current.length - 1].content === cleanAnswer
          ? current.slice(0, -1)
          : current
      );
      setAnswer(cleanAnswer);
      setError(cause instanceof Error ? cause.message : "Could not submit answer.");
    } finally {
      setBusy(false);
    }
  }

  async function submitAnswer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await sendCurrentAnswer();
  }

  function handleAnswerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
      event.preventDefault();
      void sendCurrentAnswer();
    }
  }

  function resetInterview() {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.onstop = null;
      mediaRecorderRef.current.stop();
    }
    stopMicStream();
    stopPlayback();
    setRecording(false);
    setTranscribing(false);
    setRecordingSeconds(0);
    setVoiceStatus("");
    setInterviewId(null);
    setMessages([]);
    setReport(null);
    setRemaining(0);
    setAnswer("");
    setError("");
    toast.info("Interview session ended.");
  }

  const questionNumber = Math.max(1, questionCount - remaining + (interviewId ? 1 : 0));
  const progress = report
    ? 100
    : interviewId
      ? ((questionCount - remaining) / questionCount) * 100
      : 0;

  return (
    <div className="page-stack">
      <section className="page-title-row practice-title">
        <div>
          <h1>Practice</h1>
          <p>
            {interviewId
              ? `${position} · ${level} · ${interviewType.replaceAll("_", " ")}`
              : "Configure your role to start an interview."}
          </p>
        </div>
        {interviewId && !report && (
          <button
            className="button button-outline button-small"
            type="button"
            onClick={resetInterview}
          >
            End session
          </button>
        )}
      </section>

      {!interviewId ? (
        <section className="practice-setup-wrap">
          <aside className="panel setup-panel">
            <div className="panel-heading">
              <div>
                <h2>Setup</h2>
              </div>
              <span className="setup-count">{questionCount} Qs</span>
            </div>

          <form className="setup-form" onSubmit={startInterview}>
            <div className="preset-row" aria-label="Quick role presets">
              {ROLE_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  className={position === preset ? "preset-chip active" : "preset-chip"}
                  onClick={() => setPosition(preset)}
                  disabled={busy || !!interviewId}
                >
                  {preset}
                </button>
              ))}
            </div>

            <label className="form-label">
              Target role
              <input
                value={position}
                onChange={(event) => setPosition(event.target.value)}
                required
                minLength={2}
                maxLength={120}
                placeholder="e.g. GenAI Engineer"
                disabled={busy || !!interviewId}
              />
            </label>

            <div className="form-two-col">
              <label className="form-label">
                Experience level
                <select
                  value={level}
                  onChange={(event) => setLevel(event.target.value)}
                  disabled={busy || !!interviewId}
                >
                  <option value="junior">Entry level</option>
                  <option value="mid">Mid-level</option>
                  <option value="senior">Senior</option>
                  <option value="staff">Staff</option>
                </select>
              </label>

              <label className="form-label">
                Questions
                <select
                  value={questionCount}
                  onChange={(event) => setQuestionCount(Number(event.target.value))}
                  disabled={busy || !!interviewId}
                >
                  {[3, 4, 5, 6, 7, 8, 9, 10].map((count) => (
                    <option key={count} value={count}>
                      {count} questions
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <fieldset className="style-field">
              <legend>Interview type</legend>
              <div className="style-options">
                {STYLES.map((style) => (
                  <button
                    key={style.id}
                    type="button"
                    className={
                      interviewType === style.id ? "style-option selected" : "style-option"
                    }
                    onClick={() => setInterviewType(style.id)}
                    disabled={busy || !!interviewId}
                  >
                    <span className="radio-dot" />
                    <span>
                      <b>{style.label}</b>
                      <small>{style.hint}</small>
                    </span>
                  </button>
                ))}
              </div>
            </fieldset>

            {preparedFiles ? (
              <div className="prepared-documents"><div className="prepared-doc-heading"><b>Documents ready</b><Link href="/setup">Replace</Link></div><span>Resume · {preparedFiles.resume}</span><span>Job description · {preparedFiles.jobDescription}</span></div>
            ) : (
              <label className="form-label">
                <span className="form-label-row">
                  <span>Job description</span>
                  <span className="optional-label">OPTIONAL</span>
                </span>
                <textarea
                  value={jobDescription}
                  onChange={(event) => setJobDescription(event.target.value)}
                  placeholder="Paste a job description to tailor questions (or upload Resume + JD in Setup)."
                  rows={4}
                  maxLength={20_000}
                  disabled={busy}
                />
              </label>
            )}

            <button
              className="button button-dark setup-submit"
              type="submit"
              disabled={busy}
            >
              {busy ? <span className="spinner" /> : null}
              Begin interview <span>→</span>
            </button>
          </form>
        </aside>
      </section>
      ) : (
        <section className="practice-session-wrap">
        <section className="panel session-panel" aria-label="Interview conversation">
          <header className="session-header">
            <div className="session-title">
              <h2>
                {report
                  ? "Session complete"
                  : interviewId
                    ? "Live interview"
                    : "Interview"}
              </h2>
            </div>
            <div className="session-header-right">
              <button
                type="button"
                className={voiceRepliesEnabled ? "voice-mode-toggle is-active" : "voice-mode-toggle"}
                onClick={() => {
                  const next = !voiceRepliesEnabled;
                  setVoiceRepliesEnabled(next);
                  if (!next) stopPlayback();
                }}
                aria-pressed={voiceRepliesEnabled}
                title="Automatically read AI interview questions aloud with ElevenLabs"
              >
                <svg viewBox="0 0 20 20" aria-hidden="true">
                  <path d="M3 8v4h3.5L11 16V4L6.5 8H3Z" />
                  {voiceRepliesEnabled ? (
                    <path d="M14 7.5a4 4 0 0 1 0 5M16.2 5.2a7 7 0 0 1 0 9.6" />
                  ) : (
                    <path d="m14 8 4 4m0-4-4 4" />
                  )}
                </svg>
                {voiceRepliesEnabled ? "Voice questions: On" : "Voice questions: Off"}
              </button>
              {interviewId ? (
                <div className="session-progress">
                  <span>
                    {report ? "COMPLETE" : `QUESTION ${questionNumber} OF ${questionCount}`}
                  </span>
                  <div className="progress-track">
                    <i style={{ width: `${progress}%` }} />
                  </div>
                </div>
              ) : (
                <span className="waiting-state">
                  <i /> READY
                </span>
              )}
            </div>
          </header>

          <div
            className={
              messages.length ? "conversation has-messages" : "conversation empty-conversation"
            }
          >
            {!messages.length ? (
              <div className="conversation-empty">
                <div className="empty-orbit">
                  <span>i.</span>
                  <i />
                  <b />
                </div>
                <h3>Start a session</h3>
                <p>
                  Select a role and interview type on the left, then click Begin interview.
                </p>
              </div>
            ) : (
              messages.map((message, index) => (
                <article
                  className={`message ${message.role}`}
                  key={`${index}-${message.role}`}
                >
                  {message.role === "assistant" && (
                    <img src="/logo.jpg" alt="IntervueAI" className="message-avatar-img" />
                  )}
                  <div className="message-body">
                    <div className="message-meta">
                      {message.role === "assistant" ? "INTERVUEAI" : "YOU"}
                      <span>
                        {message.role === "assistant" ? "INTERVIEWER" : "CANDIDATE"}
                      </span>
                      {message.role === "assistant" && (
                        <button
                          type="button"
                          className={
                            speakingIndex === index ? "message-speak-btn is-playing" : "message-speak-btn"
                          }
                          onClick={() => void speakMessage(index, message.content)}
                          disabled={ttsLoadingIndex === index}
                          title={speakingIndex === index ? "Stop audio" : "Listen to question"}
                        >
                          {ttsLoadingIndex === index
                            ? "Loading…"
                            : speakingIndex === index
                              ? "■ Stop"
                              : "▶ Listen"}
                        </button>
                      )}
                    </div>
                    <div className="message-bubble">{message.content}</div>
                    {message.feedback && <FeedbackCard feedback={message.feedback} />}
                    {!!message.evidence?.length && (
                      <details className="evidence-box">
                        <summary>
                          ⌕ <b>Role context used</b>
                          <small>{message.evidence.length} excerpts</small>
                        </summary>
                        <div>
                          {message.evidence.map((item, itemIndex) => (
                            <div
                              className="evidence-item"
                              key={`${item.source}-${itemIndex}`}
                            >
                              <b>{item.source}</b>
                              <p>{item.content}</p>
                            </div>
                          ))}
                        </div>
                      </details>
                    )}
                  </div>
                </article>
              ))
            )}
            {busy && (
              <div className="thinking">
                <span className="typing-dots">
                  <i />
                  <i />
                  <i />
                </span>
                Thinking…
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {error && (
            <div className="notice notice-error practice-error" role="alert">
              <b>Error:</b> {error}
            </div>
          )}

          {interviewId && !report && (
            <form className="answer-form" onSubmit={submitAnswer}>
              <textarea
                value={answer}
                onChange={(event) => setAnswer(event.target.value)}
                onKeyDown={handleAnswerKeyDown}
                placeholder="Write your answer or record with your microphone…"
                rows={4}
                maxLength={10_000}
                disabled={busy}
              />
              {(voiceStatus || !micSupported) && (
                <div className={recording ? "voice-status is-listening" : "voice-status"} role="status" aria-live="polite">
                  {voiceStatus || "Microphone recording is unavailable in this browser."}
                </div>
              )}
              <div className="answer-footer">
                <span>⌘Enter to send</span>
                <div className="voice-controls">
                  <button
                    className={recording ? "voice-button is-listening" : "voice-button"}
                    type="button"
                    onClick={toggleVoiceInput}
                    disabled={busy || transcribing || !micSupported}
                    aria-pressed={recording}
                    title={micSupported ? "Record your answer" : "Voice input is not supported in this browser"}
                  >
                    {transcribing ? (
                      <span className="spinner" />
                    ) : (
                      <svg viewBox="0 0 20 20" aria-hidden="true">
                        <rect x="7" y="2.5" width="6" height="10" rx="3" />
                        <path d="M4.5 9.5a5.5 5.5 0 0 0 11 0M10 15v2.5m-3 0h6" />
                      </svg>
                    )}
                    {transcribing
                      ? "Transcribing…"
                      : recording
                        ? `Stop (${Math.floor(recordingSeconds / 60)}:${String(recordingSeconds % 60).padStart(2, "0")})`
                        : micSupported
                          ? "Record"
                          : "Voice unavailable"}
                  </button>
                  <button
                    className="button button-dark send-button"
                    type="submit"
                    disabled={busy || recording || transcribing || !answer.trim()}
                  >
                    {busy ? <span className="spinner" /> : "Send answer ↑"}
                  </button>
                </div>
              </div>
            </form>
          )}

          {report && <ReportCard report={report} onReset={resetInterview} />}
        </section>
      </section>
      )}

      <div className="page-foot">
        <Link href="/dashboard">← Back to overview</Link>
      </div>
    </div>
  );
}

function FeedbackCard({ feedback }: { feedback: Feedback }) {
  const dimensions = [
    ["Technical accuracy", feedback.technical_accuracy],
    ["Relevance", feedback.relevance],
    ["Completeness", feedback.completeness],
    ["Communication", feedback.communication_score],
  ].filter((item): item is [string, number] => typeof item[1] === "number");

  return (
    <details className="feedback-card">
      <summary>
        <span className="feedback-score">
          {feedback.score}
          <small>/10</small>
        </span>
        <span>Answer feedback</span>
        <span className="feedback-expand">VIEW DETAILS ＋</span>
      </summary>
      {dimensions.length > 0 && (
        <div className="feedback-dimensions">
          {dimensions.map(([label, value]) => (
            <div className="feedback-dimension" key={label}>
              <div>
                <span>{label}</span>
                <b>{value}/10</b>
              </div>
              <div className="dimension-track">
                <i style={{ width: `${value * 10}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
      <div className="feedback-grid">
        <section>
          <b>Understanding</b>
          <p>{feedback.understanding}</p>
        </section>
        <section>
          <b>Communication</b>
          <p>{feedback.communication}</p>
        </section>
        <section>
          <b>Strengths</b>
          <ul>
            {feedback.strengths.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </section>
        <section>
          <b>To improve</b>
          <ul>
            {feedback.improvements.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </section>
        {feedback.follow_up_question && (
          <section className="feedback-followup">
            <b>Potential follow-up</b>
            <p>{feedback.follow_up_question}</p>
          </section>
        )}
      </div>
    </details>
  );
}

function ReportCard({ report, onReset }: { report: Report; onReset: () => void }) {
  const skills = [
    ["Technical", report.technical_skills],
    ["Communication", report.communication_skills],
    ["Problem solving", report.problem_solving],
  ] as const;

  return (
    <section className="final-report">
      <div className="report-heading">
        <div>
          <span className="section-kicker">03 / SESSION REPORT</span>
          <h2>Your practice, summarized.</h2>
        </div>
        <div className="final-score">
          <b>{report.overall_score}</b>
          <span>/ 10</span>
        </div>
      </div>
      <p className="final-summary">{report.summary}</p>
      <div className="recommendation-line">
        <span>RECOMMENDATION</span>
        <b>{report.recommendation.replaceAll("_", " ")}</b>
      </div>
      <div className="final-skills">
        {skills.map(([name, score]) => (
          <div className="final-skill" key={name}>
            <span>{name}</span>
            <div>
              <i style={{ width: `${score * 10}%` }} />
            </div>
            <b>
              {score}
              <small>/10</small>
            </b>
          </div>
        ))}
      </div>
      <div className="final-columns">
        <section>
          <h3>What went well</h3>
          <ul>
            {report.strengths.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </section>
        <section>
          <h3>Next to work on</h3>
          <ul>
            {report.areas_to_improve.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </section>
      </div>
      <section className="study-topics">
        <h3>Suggested topics</h3>
        <div>
          {report.suggested_topics_to_study.map((item, index) => (
            <span key={index}>{item}</span>
          ))}
        </div>
      </section>
      <div className="report-actions">
        <button className="button button-dark" type="button" onClick={onReset}>
          Practice again <span>→</span>
        </button>
        <Link className="button button-outline" href="/reports">
          View report library ↗
        </Link>
      </div>
    </section>
  );
}
