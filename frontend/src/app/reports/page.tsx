"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useToast } from "@/components/toast";
import { deleteInterview, formatDate, InterviewSummary, request } from "@/lib/api";

export default function ReportsPage() {
  const toast = useToast();
  const [interviews, setInterviews] = useState<InterviewSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    request<InterviewSummary[]>("/interviews")
      .then(setInterviews)
      .catch((cause) => setError(cause instanceof Error ? cause.message : "Could not load reports."))
      .finally(() => setLoading(false));
  }, []);

  async function handleDelete(id: string) {
    setError("");
    setDeletingId(id);
    try {
      await deleteInterview(id);
      setInterviews((current) => current.filter((item) => item.id !== id));
      toast.success("Interview deleted.");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Could not delete session.";
      setError(message);
      toast.error(message);
    } finally {
      setDeletingId(null);
    }
  }

  const filtered = useMemo(() => interviews.filter((item) => {
    const statusMatches = filter === "all" || (filter === "completed" ? item.status === "completed" : item.status !== "completed");
    const queryMatches = `${item.position} ${item.interview_type} ${item.level}`.toLowerCase().includes(query.toLowerCase());
    return statusMatches && queryMatches;
  }), [filter, interviews, query]);
  const completed = interviews.filter((item) => item.status === "completed");
  const averageScore = completed.length
    ? (completed.reduce((sum, item) => sum + (item.overall_score ?? 0), 0) / completed.length).toFixed(1)
    : "—";

  return (
    <div className="page-stack">
      <section className="page-title-row">
        <div>
          <h1>Reports</h1>
          <p>Completed interviews and scorecards.</p>
        </div>
        <Link className="button button-dark" href="/practice">New interview <span>→</span></Link>
      </section>

      <section className="report-summary-grid">
        <SummaryCard label="REPORTS READY" value={loading ? "…" : String(completed.length)} caption="Completed interviews" />
        <SummaryCard label="AVERAGE SCORE" value={loading ? "…" : averageScore} suffix={completed.length ? "/10" : ""} caption="Across completed sessions" />
        <SummaryCard label="IN PROGRESS" value={loading ? "…" : String(interviews.filter((item) => item.status !== "completed").length)} caption="Sessions still underway" />
      </section>

      <section className="panel report-library">
        <div className="library-toolbar">
          <div><span className="section-kicker">SESSION LIBRARY</span><h2>All interviews</h2></div>
          <label className="search-field">
            <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5" /><path d="m13 13 4 4" /></svg>
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search roles" />
          </label>
        </div>
        <div className="filter-row" role="group" aria-label="Filter sessions">
          {[{ id: "all", label: "All sessions" }, { id: "completed", label: "Completed" }, { id: "active", label: "In progress" }].map((item) => (
            <button key={item.id} type="button" onClick={() => setFilter(item.id)} className={filter === item.id ? "filter-pill selected" : "filter-pill"}>
              {item.label}{item.id === "all" && <small>{interviews.length}</small>}
            </button>
          ))}
        </div>

        {error && <div className="notice notice-error" role="alert">{error}</div>}
        {loading ? <div className="loading-state">Loading reports…</div> : filtered.length ? (
          <div className="report-list">{filtered.map((item, index) => <ReportRow key={item.id} item={item} index={index} deleting={deletingId === item.id} onDelete={handleDelete} />)}</div>
        ) : (
          <div className="empty-list report-empty">
            <div className="empty-icon">⌕</div>
            <h3>{query ? "No matching sessions." : "No reports yet."}</h3>
            <p>{query ? "Try a different search or filter." : "Complete an interview to see its report here."}</p>
            {!interviews.length && <Link className="button button-dark button-small" href="/practice">New interview <span>→</span></Link>}
          </div>
        )}
      </section>
      <div className="page-foot"><span>INTERVUEAI</span><span>Saved in your workspace</span></div>
    </div>
  );
}

function SummaryCard({ label, value, suffix = "", caption }: { label: string; value: string; suffix?: string; caption: string }) {
  return <article className="report-summary-card"><span>{label}</span><b>{value}<i>{suffix}</i></b><small>{caption}</small></article>;
}

function ReportRow({
  item,
  index,
  deleting,
  onDelete,
}: {
  item: InterviewSummary;
  index: number;
  deleting: boolean;
  onDelete: (id: string) => void;
}) {
  const toast = useToast();
  const [confirming, setConfirming] = useState(false);
  const [copied, setCopied] = useState(false);
  const report = item.report;
  const skills = report ? [
    { name: "Technical", score: report.technical_skills },
    { name: "Communication", score: report.communication_skills },
    { name: "Problem solving", score: report.problem_solving },
  ] : [];

  function copySummary() {
    if (!report) return;
    const text = [
      `${item.position} (${item.level} · ${item.interview_type.replaceAll("_", " ")})`,
      `Score: ${report.overall_score}/10 · Recommendation: ${report.recommendation.replaceAll("_", " ")}`,
      `Summary: ${report.summary}`,
      `Strengths: ${report.strengths.join("; ")}`,
      `Focus next: ${report.areas_to_improve.join("; ")}`,
    ].join("\n");
    void navigator.clipboard?.writeText(text).then(() => {
      setCopied(true);
      toast.success("Report summary copied to clipboard.");
      window.setTimeout(() => setCopied(false), 1800);
    });
  }

  return (
    <article className="report-item">
      <div className="report-index">{String(index + 1).padStart(2, "0")}</div>
      <div className="report-main">
        <div className="report-item-title">
          <h3>{item.position}</h3>
          <span className={item.status === "completed" ? "status-tag done" : "status-tag pending"}><i />{item.status === "completed" ? "Completed" : "In progress"}</span>
        </div>
        <div className="report-meta">{item.interview_type.replaceAll("_", " ")} <span>·</span> {item.level} <span>·</span> {formatDate(item.created_at)}</div>
        {report && <p className="report-preview">{report.summary}</p>}
        {item.status !== "completed" && <div className="item-progress"><span>{item.answered_count} of {item.question_count} answers</span><div><i style={{ width: `${Math.min(100, item.answered_count / item.question_count * 100)}%` }} /></div></div>}
        <div className="report-row-actions">
          {confirming ? (
            <>
              <button type="button" className="row-confirm-btn" disabled={deleting} onClick={() => onDelete(item.id)}>
                {deleting ? "Deleting…" : "Confirm delete"}
              </button>
              <button type="button" className="row-cancel-btn" disabled={deleting} onClick={() => setConfirming(false)}>
                Cancel
              </button>
            </>
          ) : (
            <button type="button" className="row-delete-btn" onClick={() => setConfirming(true)}>
              Delete
            </button>
          )}
        </div>
      </div>
      <div className="report-score">{item.overall_score == null ? <span>—</span> : <><b>{item.overall_score}</b><small>/10</small></>}</div>
      {report ? (
        <details className="report-details">
          <summary aria-label={`Show ${item.position} report`}>⌄</summary>
          <div className="report-detail-popover">
            <div className="detail-scoreline">
              <b>{report.recommendation.replaceAll("_", " ")}</b>
              <span>Recommendation</span>
              <button type="button" className="copy-report-btn" onClick={copySummary}>
                {copied ? "Copied ✓" : "Copy summary"}
              </button>
            </div>
            <p>{report.summary}</p>
            <div className="detail-skills">{skills.map((skill) => <div key={skill.name}><span>{skill.name}</span><b>{skill.score}/10</b><i><em style={{ width: `${skill.score * 10}%` }} /></i></div>)}</div>
            <div className="detail-columns">
              <div><b>Strengths</b><ul>{report.strengths.map((point, pointIndex) => <li key={pointIndex}>{point}</li>)}</ul></div>
              <div><b>Focus next</b><ul>{report.areas_to_improve.map((point, pointIndex) => <li key={pointIndex}>{point}</li>)}</ul></div>
            </div>
            <div className="topic-tags">{report.suggested_topics_to_study.map((topic) => <span key={topic}>{topic}</span>)}</div>
          </div>
        </details>
      ) : <Link className="continue-link" href="/practice" aria-label="Continue practicing">↗</Link>}
    </article>
  );
}
