"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { AuthCard } from "@/components/auth-card";
import { API_DOCS_URL } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const navigation = [
  { href: "/dashboard", label: "Overview", icon: "grid", shortcut: "1" },
  { href: "/setup", label: "Prepare", icon: "file", shortcut: "2" },
  { href: "/practice", label: "Practice", icon: "spark", shortcut: "3" },
  { href: "/reports", label: "Reports", icon: "chart", shortcut: "4" },
] as const;

function NavIcon({ name }: { name: (typeof navigation)[number]["icon"] }) {
  if (name === "grid") {
    return (
      <svg viewBox="0 0 20 20" aria-hidden="true">
        <rect x="3" y="3" width="5" height="5" rx="1" />
        <rect x="12" y="3" width="5" height="5" rx="1" />
        <rect x="3" y="12" width="5" height="5" rx="1" />
        <rect x="12" y="12" width="5" height="5" rx="1" />
      </svg>
    );
  }
  if (name === "spark") {
    return (
      <svg viewBox="0 0 20 20" aria-hidden="true">
        <path d="m10 2 1.7 5.5L17 9l-5.3 1.6L10 16l-1.7-5.4L3 9l5.3-1.5L10 2Z" />
        <path d="m16 13 .7 2.3L19 16l-2.3.7L16 19l-.7-2.3L13 16l2.3-.7L16 13Z" />
      </svg>
    );
  }
  if (name === "file") {
    return (
      <svg viewBox="0 0 20 20" aria-hidden="true">
        <path d="M5 2.75h6l4 4v10.5H5z" />
        <path d="M11 2.75v4h4M7.5 11h5m-5 3h5" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 20 20" aria-hidden="true">
      <path d="M3 16V9m7 7V4m7 12v-5" />
      <path d="M2 17h16" />
    </svg>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, hydrated, loginDemo, logout } = useAuth();
  const [cmdOpen, setCmdOpen] = useState(false);

  const isLanding = pathname === "/";

  useEffect(() => {
    if (isLanding) return;
    function onKeyDown(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCmdOpen((open) => !open);
      } else if (event.key === "Escape") {
        setCmdOpen(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isLanding]);

  if (isLanding) {
    return <>{children}</>;
  }

  if (!hydrated) {
    return (
      <div className="auth-gate">
        <div className="loading-state">Loading workspace…</div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="auth-gate">
        <div style={{ display: "grid", gap: 12, width: "min(420px, 100%)" }}>
          <AuthCard redirectTo={pathname} />
          <Link href="/" className="button button-ghost" style={{ justifySelf: "center" }}>
            ← Back to landing page
          </Link>
        </div>
      </div>
    );
  }

  const pageName =
    navigation.find((item) => pathname.startsWith(item.href))?.label ?? "Workspace";

  async function handleSignOut() {
    setCmdOpen(false);
    await logout();
    router.push("/");
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" href="/" aria-label="IntervueAI home">
          <img src="/logo.jpg" alt="IntervueAI logo" className="brand-logo" />
          <span>
            intervue<span className="brand-ai">AI</span>
          </span>
        </Link>

        <div className="workspace-switch">
          <span className="workspace-avatar">{user.initials}</span>
          <span>
            <b>Personal workspace</b>
            <small>{user.mode === "neon" ? "Neon Auth" : "Demo plan"}</small>
          </span>
          <span className="switch-badge">{user.mode === "neon" ? "AUTH" : "DEMO"}</span>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map((item) => {
            const active = pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={active ? "nav-item active" : "nav-item"}
                aria-current={active ? "page" : undefined}
              >
                <NavIcon name={item.icon} />
                {item.label}
                {item.href === "/reports" && <span className="nav-shortcut">↗</span>}
              </Link>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="provider-card">
            <span className="provider-indicator" />
            <span>
              <b>Groq connected</b>
              <small>AI provider</small>
            </span>
            <span className="provider-check">✓</span>
          </div>
          <a
            className="sidebar-docs"
            href={API_DOCS_URL}
            target="_blank"
            rel="noreferrer"
          >
            API documentation <span>↗</span>
          </a>
          <div className="profile-row">
            <span className="profile-avatar">{user.initials}</span>
            <span>
              <b>{user.name}</b>
              <small>{user.email}</small>
            </span>
            <button
              type="button"
              className="logout-button"
              onClick={handleSignOut}
              title="Sign out of demo"
            >
              Sign out
            </button>
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="breadcrumbs">
            <Link href="/" style={{ textDecoration: "none" }}>
              IntervueAI
            </Link>
            <b>/</b>
            <strong>{pageName}</strong>
          </div>
          <div className="topbar-actions">
            <button
              type="button"
              className="command-trigger"
              onClick={() => setCmdOpen(true)}
              aria-label="Quick navigation"
            >
              <span>Quick jump</span>
              <span>
                <kbd>⌘</kbd> <kbd>K</kbd>
              </span>
            </button>
            <span className="topbar-divider" />
            <Link href="/setup" className="button button-dark button-small">
              New session
            </Link>
            <button
              type="button"
              className="button button-outline button-small mobile-signout-btn"
              onClick={handleSignOut}
            >
              Sign out
            </button>
            <span className="header-avatar" title={user.name}>
              {user.initials}
            </span>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>

      {cmdOpen && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label="Quick navigation"
          onClick={() => setCmdOpen(false)}
        >
          <div className="cmdk-card" onClick={(e) => e.stopPropagation()}>
            <div className="cmdk-header">
              <span>QUICK NAVIGATION</span>
              <kbd>ESC</kbd>
            </div>
            <div className="cmdk-list">
              {navigation.map((item) => (
                <button
                  key={item.href}
                  type="button"
                  className="cmdk-item"
                  onClick={() => {
                    setCmdOpen(false);
                    router.push(item.href);
                  }}
                >
                  <span>Go to {item.label}</span>
                  <small>{item.href}</small>
                </button>
              ))}
              <button
                type="button"
                className="cmdk-item"
                onClick={() => {
                  setCmdOpen(false);
                  router.push("/");
                }}
              >
                <span>Landing page</span>
                <small>/</small>
              </button>
              <button type="button" className="cmdk-item" onClick={handleSignOut}>
                <span>Sign out ({user.name})</span>
                <small>Demo session</small>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
