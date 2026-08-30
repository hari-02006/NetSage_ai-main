import { useCallback, useEffect, useState } from "react";

export type SessionUser = { id: string; email: string; name: string };
export type Session = { token: string; user: SessionUser };

const KEY = "netsage.session";

export function getSession(): Session | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}

export function setSession(s: Session) {
  window.localStorage.setItem(KEY, JSON.stringify(s));
}

export function clearSession() {
  window.localStorage.removeItem(KEY);
}

/** Reactive session for client components (nav, auth pages, guards). */
export function useSession(): [Session | null, (s: Session | null) => void] {
  const [session, set] = useState<Session | null>(null);
  useEffect(() => {
    const t = setTimeout(() => set(getSession()), 0);
    return () => clearTimeout(t);
  }, []);
  const update = useCallback((s: Session | null) => {
    if (s) setSession(s);
    else clearSession();
    set(s);
  }, []);
  return [session, update];
}