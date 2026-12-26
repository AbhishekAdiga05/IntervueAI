"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChangeEvent, DragEvent, FormEvent, useState } from "react";
import { useToast } from "@/components/toast";
import { parseDocuments } from "@/lib/api";

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ACCEPTED_EXTENSIONS = new Set([".pdf", ".docx", ".txt", ".md", ".text"]);
const ACCEPTED_MIME_TYPES = new Set([
  "application/pdf",
  "application/x-pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "text/plain",
  "text/markdown",
  "text/x-markdown",
]);
const ACCEPTED_TYPES =
  ".pdf,.docx,.txt,.md,.text,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain";
const INTERVIEW_TYPES = [
  { id: "technical", title: "Technical", detail: "Core skills and concepts" },
  { id: "behavioral", title: "Behavioral", detail: "Experience and impact" },
  { id: "system_design", title: "System design", detail: "Architecture and tradeoffs" },
];

type DocumentKind = "resume" | "jobDescription";

function UploadCard({
  kind,
  title,
  description,
  file,
  error,
  onSelect,
}: {
  kind: DocumentKind;
  title: string;
  description: string;
  file: File | null;
  error: string;
  onSelect: (kind: DocumentKind, file: File | null) => void;
}) {
  const [dragging, setDragging] = useState(false);

  function choose(event: ChangeEvent<HTMLInputElement>) {
    onSelect(kind, event.target.files?.[0] ?? null);
    event.target.value = "";
  }

  function drop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    onSelect(kind, event.dataTransfer.files?.[0] ?? null);
  }

  return (
    <div className="document-field">
      <div className="document-field-title"><span>{title}</span><b>REQUIRED</b></div>
      <div className="upload-control">
      <label
        className={`upload-dropzone${dragging ? " dragging" : ""}${file ? " has-file" : ""}`}
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={drop}
      >
        <input type="file" accept={ACCEPTED_TYPES} onChange={choose} aria-label={`Upload ${title.toLowerCase()}`} />
        <span className="upload-icon">{file ? "✓" : "↑"}</span>
        <span className="upload-copy">
          <b>{file ? file.name : "Choose a file or drag it here"}</b>
          <small>{file ? `${(file.size / 1024).toFixed(0)} KB · ready to parse` : description}</small>
        </span>
      </label>
      {file && <button className="remove-file" type="button" aria-label={`Remove ${title.toLowerCase()}`} onClick={() => onSelect(kind, null)}>×</button>}
      </div>
      {error && <p className="upload-error" role="alert">{error}</p>}
    </div>
  );
}

export default function SetupPage() {
  const router = useRouter();
  const toast = useToast();
  const [resume, setResume] = useState<File | null>(null);
  const [jobDescription, setJobDescription] = useState<File | null>(null);
  const [fileErrors, setFileErrors] = useState<Record<DocumentKind, string>>({ resume: "", jobDescription: "" });
  const [position, setPosition] = useState("GenAI Engineer");
  const [level, setLevel] = useState("junior");
  const [interviewType, setInterviewType] = useState("technical");
  const [questionCount, setQuestionCount] = useState(5);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function selectFile(kind: DocumentKind, file: File | null) {
    setFileErrors((current) => ({ ...current, [kind]: "" }));
    if (file) {
      const lastDot = file.name.lastIndexOf(".");
      const extension = lastDot > 0 ? file.name.slice(lastDot).toLowerCase() : "";
      const mimeType = file.type.split(";")[0].trim().toLowerCase();
      const isGenericMobileFile =
        extension === "" && (mimeType === "" || mimeType === "application/octet-stream");
      const hasValidExtension = ACCEPTED_EXTENSIONS.has(extension);
      const hasValidMime = ACCEPTED_MIME_TYPES.has(mimeType);

      if (!isGenericMobileFile && !hasValidExtension && !(extension === "" && hasValidMime)) {
        if (kind === "resume") setResume(null);
        else setJobDescription(null);
        const msg = "Use a PDF, DOCX, TXT, or Markdown file.";
        setFileErrors((current) => ({ ...current, [kind]: msg }));
        toast.error(msg);
        return;
      }
      if (file.size === 0) {
        if (kind === "resume") setResume(null);
        else setJobDescription(null);
        const msg = "This file is empty. Choose a non-empty document.";
        setFileErrors((current) => ({ ...current, [kind]: msg }));
        toast.error(msg);
        return;
      }
      if (file.size > MAX_FILE_SIZE) {
        if (kind === "resume") setResume(null);
        else setJobDescription(null);
        const msg = "Files must be 10 MB or smaller.";
        setFileErrors((current) => ({ ...current, [kind]: msg }));
        toast.error(msg);
        return;
      }
      toast.success(`${kind === "resume" ? "Resume" : "Job description"} "${file.name}" added.`);
    } else {
      toast.info(`${kind === "resume" ? "Resume" : "Job description"} removed.`);
    }
    if (kind === "resume") setResume(file);
    else setJobDescription(file);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const cleanPosition = position.trim();
    if (cleanPosition.length < 2) {
      setError("Enter a target role with at least 2 characters.");
      return;
    }
    if (!resume || !jobDescription) {
      setError("Upload both your resume and the job description to continue.");
      return;
    }
    setBusy(true);
    try {
      const parsed = await parseDocuments(resume, jobDescription);
      try {
        window.sessionStorage.setItem("intervueai_practice_setup", JSON.stringify({
          position: cleanPosition,
          level,
          interview_type: interviewType,
          question_count: questionCount,
          ...parsed,
        }));
      } catch {
        throw new Error("Could not save session data in browser storage. Check storage permissions or disable private browsing.");
      }
      toast.success("Documents verified! Starting interview…");
      router.push("/practice");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Could not process these documents.";
      const lowered = message.toLowerCase();
      if (lowered.includes("resume") && !lowered.includes("job description")) {
        setFileErrors((current) => ({ ...current, resume: message }));
      } else if (lowered.includes("job description") && !lowered.includes("resume")) {
        setFileErrors((current) => ({ ...current, jobDescription: message }));
      }
      setError(message);
      toast.error(message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page-stack setup-page">
      <section className="page-title-row setup-page-title">
        <div>
          <h1>Prepare interview</h1>
          <p>Upload your resume and job description to tailor the questions.</p>
        </div>
      </section>

      <form className="setup-page-grid" onSubmit={submit}>
        <section className="panel document-panel">
          <div className="panel-heading">
            <div><h2>Documents</h2></div>
          </div>
          <div className="document-fields">
            <UploadCard kind="resume" title="Resume" description="PDF, DOCX, or TXT · up to 10 MB" file={resume} error={fileErrors.resume} onSelect={selectFile} />
            <UploadCard kind="jobDescription" title="Job description" description="PDF, DOCX, TXT, or Markdown · up to 10 MB" file={jobDescription} error={fileErrors.jobDescription} onSelect={selectFile} />
          </div>
        </section>

        <section className="panel role-panel">
          <div className="panel-heading">
            <div><h2>Interview details</h2></div>
          </div>
          <div className="role-form-fields">
            <label className="form-label">Target role<input value={position} onChange={(event) => setPosition(event.target.value)} required minLength={2} maxLength={120} placeholder="e.g. GenAI Engineer" disabled={busy} /></label>
            <div className="form-two-col"><label className="form-label">Experience level<select value={level} onChange={(event) => setLevel(event.target.value)} disabled={busy}><option value="junior">Entry level</option><option value="mid">Mid-level</option><option value="senior">Senior</option><option value="staff">Staff</option></select></label><label className="form-label">Question count<select value={questionCount} onChange={(event) => setQuestionCount(Number(event.target.value))} disabled={busy}>{[3, 4, 5, 6, 7, 8, 9, 10].map((count) => <option key={count} value={count}>{count} questions</option>)}</select></label></div>
            <fieldset className="style-field"><legend>Interview type</legend><div className="setup-type-options">{INTERVIEW_TYPES.map((type) => <label key={type.id} className={interviewType === type.id ? "setup-type-card selected" : "setup-type-card"}><input type="radio" name="interview_type" value={type.id} checked={interviewType === type.id} onChange={() => setInterviewType(type.id)} /><span className="setup-radio" /><span><b>{type.title}</b><small>{type.detail}</small></span></label>)}</div></fieldset>
          </div>
        </section>

        <div className="setup-page-actions">
          {error && <div className="notice notice-error" role="alert">{error}</div>}
          <div>
            <Link className="back-link" href="/dashboard">← Back to overview</Link>
            <button className="button button-dark" type="submit" disabled={busy}>{busy ? <><span className="spinner" /> Reading documents…</> : <>Continue to interview <span>→</span></>}</button>
          </div>
        </div>
      </form>
    </div>
  );
}
