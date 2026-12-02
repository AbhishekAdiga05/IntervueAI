"use client";

import { createAuthClient } from "@neondatabase/auth/next";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export const authClient = createAuthClient();

export type AppUser = {
  name: string;
  email: string;
  role: string;
  initials: string;
  mode: "neon" | "demo";
};

const STORAGE_KEY = "intervueai_demo_user";

export const DEFAULT_DEMO_USER: AppUser = {
  name: "Alex Rivera",
  email: "alex@demo.intervue.ai",
  role: "Candidate · Demo",
  initials: "AR",
  mode: "demo",
};

type AuthContextValue = {
  user: AppUser | null;
  hydrated: boolean;
  loginDemo: (overrides?: Partial<Pick<AppUser, "name" | "email">>) => AppUser;
  signInWithEmail: (email: string, password: string) => Promise<void>;
  signUpWithEmail: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

function computeInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "U";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const sessionState = authClient.useSession();
  const [demoUser, setDemoUser] = useState<AppUser | null>(null);
  const [demoHydrated, setDemoHydrated] = useState(false);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as Omit<AppUser, "mode">;
        if (parsed?.email && parsed?.name) {
          setDemoUser({ ...parsed, mode: "demo" });
        }
      }
    } catch {
      // Ignore malformed local storage
    } finally {
      setDemoHydrated(true);
    }
  }, []);

  const neonSessionUser = sessionState.data?.user;
  const user: AppUser | null = neonSessionUser
    ? {
        name: neonSessionUser.name || neonSessionUser.email.split("@")[0],
        email: neonSessionUser.email,
        role: "Member",
        initials: computeInitials(neonSessionUser.name || neonSessionUser.email),
        mode: "neon",
      }
    : demoUser;

  const hydrated = demoHydrated && !sessionState.isPending;

  function clearDemo() {
    setDemoUser(null);
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // Ignore
    }
  }

  function loginDemo(overrides?: Partial<Pick<AppUser, "name" | "email">>): AppUser {
    const name = overrides?.name?.trim() || DEFAULT_DEMO_USER.name;
    const email = overrides?.email?.trim() || DEFAULT_DEMO_USER.email;
    const nextUser: AppUser = {
      name,
      email,
      role: DEFAULT_DEMO_USER.role,
      initials: computeInitials(name),
      mode: "demo",
    };
    setDemoUser(nextUser);
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(nextUser));
    } catch {
      // Ignore storage quota errors
    }
    return nextUser;
  }

  async function signInWithEmail(email: string, password: string): Promise<void> {
    const result = await authClient.signIn.email({
      email: email.trim(),
      password,
    });
    if (result.error) {
      throw new Error(result.error.message || "Could not sign in.");
    }
    clearDemo();
    await sessionState.refetch();
  }

  async function signUpWithEmail(
    name: string,
    email: string,
    password: string
  ): Promise<void> {
    const result = await authClient.signUp.email({
      name: name.trim(),
      email: email.trim(),
      password,
    });
    if (result.error) {
      throw new Error(result.error.message || "Could not create account.");
    }
    clearDemo();
    await sessionState.refetch();
  }

  async function logout(): Promise<void> {
    clearDemo();
    if (neonSessionUser) {
      await authClient.signOut().catch(() => undefined);
      await sessionState.refetch();
    }
  }

  return (
    <AuthContext.Provider
      value={{ user, hydrated, loginDemo, signInWithEmail, signUpWithEmail, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
