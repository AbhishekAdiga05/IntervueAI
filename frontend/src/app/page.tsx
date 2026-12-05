"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AuthCard } from "@/components/auth-card";
import { API_DOCS_URL } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function LandingPage() {
  const router = useRouter();
  const { user, loginDemo, logout } = useAuth();
  const [loginOpen, setLoginOpen] = useState(false);

  function handleInstantDemo(target: "/dashboard" | "/setup" = "/dashboard") {
    loginDemo();
    router.push(target);
  }

  return (
    <div className="landing-page">
      <div className="landing-nav-wrap">
        <header className="landing-nav">
          <Link href="/" className="landing-brand">
            <img src="/logo.jpg" alt="IntervueAI logo" className="brand-logo" />
            <span>
              intervue<b>AI</b>
            </span>
          </Link>

          <nav className="landing-links" aria-label="Landing navigation">
            <a href="#how-it-works">How it works</a>
            <a href="#features">Features</a>
            <a href={API_DOCS_URL} target="_blank" rel="noreferrer">
              API Docs
            </a>
          </nav>

          <div className="landing-nav-actions">
            {user ? (
              <>
                <button
                  type="button"
                  className="button button-ghost button-small"
                  onClick={logout}
                >
                  Sign out
                </button>
                <Link href="/dashboard" className="button button-dark button-small">
                  Workspace →
                </Link>
              </>
            ) : (
              <>
                <button
                  type="button"
                  className="button button-outline button-small"
                  onClick={() => setLoginOpen(true)}
                >
                  Sign in
                </button>
                <button
                  type="button"
                  className="button button-dark button-small"
                  onClick={() => handleInstantDemo("/dashboard")}
                >
                  Try demo →
                </button>
              </>
            )}
          </div>
        </header>
      </div>

      <section className="landing-hero">
        <div className="landing-hero-inner">
          <div className="hero-pill">
            <span className="hero-pill-dot" />
            <span>Voice &amp; Text Technical Interviews</span>
          </div>

          <h1>
            Technical interview practice.
            <span>Voice, feedback, and reports.</span>
          </h1>

          <p className="landing-hero-sub">
            Practice technical, behavioral, and system design interviews with voice
            or text, job-description context, and structured scoring.
          </p>

          <div className="hero-cta-row">
            {user ? (
              <>
                <Link href="/dashboard" className="button button-dark button-lg">
                  Open Workspace →
                </Link>
                <Link href="/setup" className="button button-outline button-lg">
                  Start Practice Session
                </Link>
              </>
            ) : (
              <>
                <button
                  type="button"
                  className="button button-dark button-lg"
                  onClick={() => handleInstantDemo("/dashboard")}
                >
                  Try Demo →
                </button>
                <button
                  type="button"
                  className="button button-outline button-lg"
                  onClick={() => setLoginOpen(true)}
                >
                  Sign in / Create account
                </button>
              </>
            )}
          </div>

          {user && (
            <div className="hero-demo-hint">
              Signed in as {user.name} ({user.email})
            </div>
          )}

          <div className="hero-preview-shell" aria-hidden="true">
            <div className="preview-chrome">
              <div className="preview-dots">
                <i />
                <i />
                <i />
              </div>
              <div className="preview-url">intervueai / practice</div>
              <div className="preview-badge">QUESTION 2 OF 5</div>
            </div>

            <div className="preview-body">
              <div className="preview-sidebar">
                <span className="preview-kicker">01 / CONFIGURE</span>
                <div className="preview-field">
                  <small>Target role</small>
                  <b>GenAI Engineer</b>
                </div>
                <div className="preview-field">
                  <small>Interview type</small>
                  <b>Technical · Mid-level</b>
                </div>
                <div className="preview-rag-pill">
                  <b>RAG CONTEXT ACTIVE</b>
                  Retrieved 2 excerpts from pasted job description.
                </div>
              </div>

              <div className="preview-chat">
                <div className="preview-msg ai">
                  How would you evaluate retrieval quality in a RAG pipeline before
                  shipping changes to production?
                </div>
                <div className="preview-msg user">
                  I separate retrieval from generation using context recall and MRR
                  on a golden dataset, then track groundedness and latency per chunk
                  size.
                </div>
                <div className="preview-feedback-card">
                  <div className="preview-feedback-left">
                    <span className="preview-score-box">8/10</span>
                    <div>
                      <b>Clear separation of retrieval & generation</b>
                      <small>
                        Strong metrics · Next question difficulty adapted to medium-hard
                      </small>
                    </div>
                  </div>
                  <span className="mono" style={{ fontSize: 11, color: "var(--muted)" }}>
                    DETAILS ＋
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="how-it-works" className="landing-section">
        <div className="section-header">
          <h2>How it works</h2>
          <p>Three steps from setup to scorecard.</p>
        </div>

        <div className="bento-grid">
          <article className="bento-card">
            <span className="bento-num">01</span>
            <h3>Configure your target role</h3>
            <p>
              Choose Technical, Behavioral, or System Design, set your experience
              level, and optionally paste a job description for tailored RAG prompts.
            </p>
          </article>
          <article className="bento-card">
            <span className="bento-num">02</span>
            <h3>Answer with adaptive follow-ups</h3>
            <p>
              Receive one question at a time with full session memory. Your last two
              scores automatically tune the next question&apos;s difficulty.
            </p>
          </article>
          <article className="bento-card">
            <span className="bento-num">03</span>
            <h3>Review structured scorecards</h3>
            <p>
              Get instant per-answer feedback plus a final report breaking down
              technical depth, communication, problem solving, and study topics.
            </p>
          </article>
        </div>
      </section>

      <section id="features" className="landing-section" style={{ paddingTop: 0 }}>
        <div className="section-header">
          <h2>Features</h2>
        </div>

        <div className="bento-grid">
          <article className="bento-card">
            <span className="bento-num">RAG</span>
            <h3>Role-specific context</h3>
            <p>
              See the exact resume and job-description excerpts used to tailor each
              interview question.
            </p>
          </article>
          <article className="bento-card">
            <span className="bento-num">⌘K</span>
            <h3>Keyboard-first workspace</h3>
            <p>
              Jump between Overview, Practice, and Reports with ⌘K, and submit
              answers quickly with ⌘Enter.
            </p>
          </article>
          <article className="bento-card">
            <span className="bento-num">DB</span>
            <h3>Persistent report library</h3>
            <p>
              Every completed interview and feedback breakdown is saved in your
              workspace so you can track progress over time.
            </p>
          </article>
        </div>
      </section>

      <section className="landing-cta-band">
        <h2>Ready to practice your next interview?</h2>
        <p>Start a session with your account or try the instant demo.</p>
        <div className="hero-cta-row">
          <button
            type="button"
            className="button button-dark button-lg"
            onClick={() => handleInstantDemo("/setup")}
          >
            Start a Demo Interview →
          </button>
          <button
            type="button"
            className="button button-outline button-lg"
            onClick={() => setLoginOpen(true)}
          >
            Sign in / Create account
          </button>
        </div>
      </section>

      <footer className="landing-footer">
        <div className="landing-footer-inner">
          <span className="mono">INTERVUEAI</span>
          <span>Technical interview practice</span>
        </div>
      </footer>

      {loginOpen && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="demo-login-title"
          onClick={() => setLoginOpen(false)}
        >
          <AuthCard onClose={() => setLoginOpen(false)} />
        </div>
      )}
    </div>
  );
}
