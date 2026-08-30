"use client";

import { useEffect, useLayoutEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

const KEY = "netsage-theme";

export default function ThemeToggle() {
  // Initial state must match the server render ("dark" default); the real theme
  // is synced after mount so hydration never sees a Sun/Moon mismatch.
  const [theme, setTheme] = useState<"light" | "dark">("dark");

  // Sync the icon/label to the stored/system theme once mounted. The <html>
  // data-theme attribute is already correct (set pre-paint by the layout script).
  useEffect(() => {
    const raf = requestAnimationFrame(() => {
      try {
        const t = localStorage.getItem(KEY);
        setTheme(
          t === "light" || t === "dark"
            ? t
            : window.matchMedia?.("(prefers-color-scheme: light)").matches
              ? "light"
              : "dark",
        );
      } catch {
        /* attribute already carries the theme */
      }
    });
    return () => cancelAnimationFrame(raf);
  }, []);

  // Dev StrictMode remount resets <html> attributes; re-apply from storage (no-op in prod).
  useLayoutEffect(() => {
    try {
      const t = localStorage.getItem(KEY);
      if (t === "light" || t === "dark") document.documentElement.setAttribute("data-theme", t);
    } catch {
      /* attribute already set */
    }
  }, []);

  function toggle() {
    const next: "light" | "dark" =
      document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", next);
    try {
      localStorage.setItem(KEY, next);
    } catch {
      /* non-persistent session */
    }
    setTheme(next);
  }

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
      title={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
      className="flex h-8 w-8 items-center justify-center rounded-md border border-edge bg-panel text-accent-text transition-colors hover:border-accent"
    >
      {theme === "dark" ? <Sun className="h-4 w-4" aria-hidden /> : <Moon className="h-4 w-4" aria-hidden />}
    </button>
  );
}