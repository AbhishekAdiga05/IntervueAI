"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { formatDate, InterviewSummary, request } from "@/lib/api";
import { useAuth } from "@/lib/auth";

function Arrow({ diagonal = false }: { diagonal?: boolean }) {
  return <span aria-hidden="true">{diagonal ? "↗" : "→"}</span>;
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [interviews, setInterviews] = useState<InterviewSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    request<InterviewSummary[]>("/interviews")
      .then(setInterviews)
      .catch((cause) =>
        setError(
          cause instanceof Error ? cause.message : "Could not load your interviews."
        )
      )
      .finally(() => setLoading(false));
  }, []);

  const completed = interviews.filter((item) => item.status === "completed");
  const average = completed.length
    ? (
        completed.reduce((total, item) => total + (item.overall_score ?? 0), 0) /
        completed.length
      ).toFixed(1)
    : "—";

  const firstName = user?.name.split(" ")[0] ?? "Candidate";

  return (
    <div className="page-stack">
      <section className="welcome-row">
        <div>
          <h1>Overview</h1>
          <p>Welcome back, {firstName}. Recent sessions and scores.</p>
        </div>
        <Link className="button button-dark" href="/setup">
          New interview <Arrow />
        </Link>
      </section>

      <section className="stats-grid" aria-label="Interview statistics">
        <article className="stat-card">
          <div className="stat-label">
            TOTAL SESSIONS <span className="stat-icon">◷</span>
          </div>
          <div className="stat-value">{loading ? "…" : interviews.length}</div>
          <div className="stat-caption">All interviews</div>
        </article>
        <article className="stat-card">
          <div className="stat-label">
            COMPLETED <span className="stat-icon">✓</span>
          </div>
          <div className="stat-value">{loading ? "…" : completed.length}</div>
          <div className="stat-caption">Finished interviews</div>
        </article>
        <article className="stat-card">
          <div className="stat-label">
            AVERAGE SCORE <span className="stat-icon">↗</span>
          </div>
          <div className="stat-value">
            {loading ? "…" : average}
            <small>{average !== "—" ? "/10" : ""}</small>
          </div>
          <div className="stat-caption">Completed reports</div>
        </article>
      </section>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      <section className="dashboard-grid">
        <article className="panel recent-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">YOUR ACTIVITY</span>
              <h2>Recent interviews</h2>
            </div>
            <Link className="text-link" href="/reports">
              View all <Arrow />
            </Link>
          </div>
          {loading ? (
            <div className="loading-state">Loading your practice history…</div>
          ) : interviews.length ? (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ROLE</th>
                    <th>DATE</th>
                    <th>STATUS</th>
                    <th>SCORE</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {interviews.slice(0, 6).map((item) => (
                    <tr key={item.id}>
                      <td>
                        <b>{item.position}</b>
                        <small>
                          {item.interview_type.replaceAll("_", " ")} · {item.level}
                        </small>
                      </td>
                      <td>{formatDate(item.created_at)}</td>
                      <td>
                        <span
                          className={
                            item.status === "completed"
                              ? "status-tag done"
                              : "status-tag pending"
                          }
                        >
                          <i />
                          {item.status === "completed" ? "Completed" : "In progress"}
                        </span>
                      </td>
                      <td>
                        {item.overall_score == null ? (
                          <span className="muted-dash">—</span>
                        ) : (
                          <span className="table-score">
                            {item.overall_score}
                            <small>/10</small>
                          </span>
                        )}
                      </td>
                      <td>
                        <Link
                          className="row-arrow"
                          href={item.status === "completed" ? "/reports" : "/setup"}
                          aria-label="Open interview"
                        >
                          ↗
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-list">
              <div className="empty-icon">↗</div>
              <h3>Your first session starts here.</h3>
              <p>
                Practice with a role in mind, then get clear feedback you can use.
              </p>
              <Link className="button button-dark button-small" href="/setup">
                Start practicing <Arrow />
              </Link>
            </div>
          )}
        </article>

        <aside className="dashboard-aside">
          <article className="panel score-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">PERFORMANCE</span>
                <h2>Score trend</h2>
              </div>
              <span className="plain-icon">⌁</span>
            </div>
            {completed.length ? (
              <>
                <div className="trend-top">
                  <strong>
                    {completed[0]?.overall_score ?? "—"}
                    <small>/10</small>
                  </strong>
                  <span>Latest score</span>
                </div>
                <div className="score-bars" aria-label="Recent interview scores">
                  {completed
                    .slice(0, 7)
                    .reverse()
                    .map((item) => (
                      <div
                        key={item.id}
                        title={`${item.position}: ${item.overall_score}/10`}
                      >
                        <i style={{ height: `${(item.overall_score ?? 0) * 10}%` }} />
                      </div>
                    ))}
                </div>
                <div className="trend-caption">
                  <span>Recent completed sessions</span>
                  <span>{completed.length} total</span>
                </div>
              </>
            ) : (
              <div className="chart-empty">
                <span>—</span>
                <p>Finish an interview to see your score trend.</p>
              </div>
            )}
          </article>

          <article className="panel steps-panel">
            <div className="panel-heading">
              <div>
                <h2>How it works</h2>
              </div>
            </div>
            <ol className="workflow-list">
              <li>
                <span>01</span>
                <div>
                  <b>Choose a role</b>
                  <p>Set interview type, level, and documents.</p>
                </div>
              </li>
              <li>
                <span>02</span>
                <div>
                  <b>Answer by voice or text</b>
                  <p>One question at a time with follow-ups.</p>
                </div>
              </li>
              <li>
                <span>03</span>
                <div>
                  <b>Review your report</b>
                  <p>Scores, strengths, and next topics.</p>
                </div>
              </li>
            </ol>
            <Link className="text-link workflow-link" href="/setup">
              Start practice <Arrow />
            </Link>
          </article>
        </aside>
      </section>

      <div className="page-foot">
        <span>INTERVUEAI</span>
        <span>Workspace</span>
      </div>
    </div>
  );
}
