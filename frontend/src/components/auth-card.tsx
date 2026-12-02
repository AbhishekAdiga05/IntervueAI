"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { DEFAULT_DEMO_USER, useAuth } from "@/lib/auth";

export function AuthCard({
  onClose,
  redirectTo = "/dashboard",
}: {
  onClose?: () => void;
  redirectTo?: string;
}) {
  const router = useRouter();
  const { loginDemo, signInWithEmail, signUpWithEmail } = useAuth();
  const [authMode, setAuthMode] = useState<"signin" | "signup">("signin");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (authMode === "signup") {
        await signUpWithEmail(name, email, password);
      } else {
        await signInWithEmail(email, password);
      }
      onClose?.();
      router.push(redirectTo);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  }

  function handleDemo() {
    loginDemo();
    onClose?.();
    router.push(redirectTo);
  }

  return (
    <div className="modal-card" onClick={(e) => e.stopPropagation()}>
      {onClose && (
        <button
          type="button"
          className="modal-close"
          aria-label="Close modal"
          onClick={onClose}
        >
          ×
        </button>
      )}

      <div className="modal-head">
        <div className="auth-tabs" role="tablist" aria-label="Authentication mode">
          <button
            type="button"
            role="tab"
            aria-selected={authMode === "signin"}
            className={authMode === "signin" ? "auth-tab active" : "auth-tab"}
            onClick={() => {
              setAuthMode("signin");
              setError("");
            }}
          >
            Sign in
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={authMode === "signup"}
            className={authMode === "signup" ? "auth-tab active" : "auth-tab"}
            onClick={() => {
              setAuthMode("signup");
              setError("");
            }}
          >
            Create account
          </button>
        </div>
        <h2 id="demo-login-title">
          {authMode === "signin" ? "Sign in to IntervueAI" : "Create your account"}
        </h2>
        <p>
          {authMode === "signin"
            ? "Sign in with your account or use the instant demo."
            : "Create an account or use the instant demo."}
        </p>
      </div>

      {error && (
        <div className="notice notice-error" role="alert" style={{ marginBottom: 14 }}>
          {error}
        </div>
      )}

      <form className="demo-form" onSubmit={handleSubmit}>
        {authMode === "signup" && (
          <label className="form-label">
            Full name
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              minLength={2}
              maxLength={60}
              placeholder="Alex Rivera"
              disabled={busy}
            />
          </label>
        )}

        <label className="form-label">
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            placeholder="you@example.com"
            disabled={busy}
          />
        </label>

        <label className="form-label">
          Password
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={8}
            placeholder="At least 8 characters"
            disabled={busy}
          />
        </label>

        <div className="demo-form-actions">
          <button type="submit" className="button button-dark button-lg" disabled={busy}>
            {busy ? <span className="spinner" /> : null}
            {authMode === "signin" ? "Sign in →" : "Create account →"}
          </button>

          <div className="auth-divider">
            <span>OR</span>
          </div>

          <button
            type="button"
            className="button button-outline button-lg"
            disabled={busy}
            onClick={handleDemo}
          >
            Continue with Demo ({DEFAULT_DEMO_USER.name}) →
          </button>
        </div>
      </form>
    </div>
  );
}
