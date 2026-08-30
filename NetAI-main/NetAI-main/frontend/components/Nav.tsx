"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useSession } from "@/lib/session";
import ThemeToggle from "./ThemeToggle";

type Tab = { label: string; href: string };

export default function Nav() {
  const pathname = usePathname();
  const router = useRouter();
  const [session, update] = useSession();
  const [menuOpen, setMenuOpen] = useState(false);
  const [openUp, setOpenUp] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const barRef = useRef<HTMLSpanElement>(null);
  const tabRefs = useRef<Record<string, HTMLAnchorElement | null>>({});

  // Logged-in users see the console tabs; logged-out users get the public site.
  const tabs: Tab[] = session
    ? [
        { label: "Cases", href: "/cases" },
        { label: "Dashboard", href: "/dashboard" },
      ]
    : [
        { label: "Home", href: "/" },
        { label: "About", href: "/about" },
      ];

  const activeTab = session
    ? pathname.startsWith("/cases") || pathname.startsWith("/intake")
      ? "/cases"
      : pathname.startsWith("/dashboard")
        ? "/dashboard"
        : null
    : pathname === "/"
      ? "/"
      : pathname === "/about"
        ? "/about"
        : null;

  useEffect(() => {
    const bar = barRef.current;
    const target = activeTab ? tabRefs.current[activeTab] : null;
    if (!bar || !target) {
      if (bar) bar.style.opacity = "0";
      return;
    }
    // measure after paint so the bar lands where the tab rendered
    requestAnimationFrame(() => {
      const r = target.getBoundingClientRect();
      bar.style.opacity = "1";
      bar.style.left = `${target.offsetLeft}px`;
      bar.style.width = `${r.width}px`;
    });
  }, [pathname, activeTab]);

  useEffect(() => {
    function close(e: PointerEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    }
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, []);

  useEffect(() => {
    if (!menuOpen) return;
    // After the menu renders, flip upward if it would clip past the viewport
    // bottom ("Log out" reachable even in a short window).
    const raf = requestAnimationFrame(() => {
      const el = menuRef.current;
      setOpenUp(Boolean(el && el.getBoundingClientRect().bottom > window.innerHeight));
    });
    return () => cancelAnimationFrame(raf);
  }, [menuOpen, session]);

  const initial = (session?.user.name || session?.user.email || "?").trim().charAt(0).toUpperCase();

  function logout() {
    update(null);
    router.push("/login");
  }

  return (
    <header className="relative z-30 border-b border-edge bg-base/60 backdrop-blur-sm">
      <div className="absolute inset-x-0 top-full h-px bg-linear-to-r from-transparent via-accent/25 to-transparent" aria-hidden />
      <nav className="relative mx-auto flex max-w-7xl items-center gap-6 px-4 py-3">
        <Link href={session ? "/cases" : "/"} className="flex items-center gap-2 text-sm font-semibold text-ink">
          <span className="led-pulse inline-block h-2.5 w-2.5 rounded-full bg-signal-green" aria-hidden />
          NetSage AI
        </Link>

        <div className="relative flex h-full items-center gap-6">
          {tabs.map((t) => (
            <Link
              key={t.href}
              ref={(el) => {
                tabRefs.current[t.href] = el;
              }}
              href={t.href}
              className={`relative pb-0.5 text-sm ${activeTab === t.href ? "text-ink" : "text-text-secondary hover:text-ink"}`}
            >
              {t.label}
            </Link>
          ))}
          <span
            ref={barRef}
            aria-hidden
            className="absolute -bottom-[15px] h-0.5 rounded-full bg-accent transition-[left,width] duration-150 ease-out"
            style={{ opacity: 0 }}
          />
        </div>

        <span className="ml-auto hidden text-xs text-text-secondary lg:inline">
          
        </span>

        <ThemeToggle />

        {session ? (
          <div ref={menuRef} className="relative ml-auto flex items-center lg:ml-0">
            <button
              onClick={() => setMenuOpen((v) => !v)}
              aria-expanded={menuOpen}
              aria-haspopup="menu"
              className="flex h-8 w-8 items-center justify-center rounded-full border border-edge bg-panel text-xs font-semibold text-signal-green-text transition-colors hover:border-accent"
            >
              {initial}
            </button>
            {menuOpen && (
              <div
                role="menu"
                className={`absolute right-0 z-50 w-48 overflow-hidden rounded-lg border border-edge bg-panel shadow-2xl ${
                  openUp ? "bottom-full mb-1" : "top-10"
                }`}
              >
                <p className="border-b border-edge px-3 py-2">
                  <span className="block truncate text-sm text-ink">{session.user.name || session.user.email}</span>
                  <span className="block truncate text-xs text-text-secondary">{session.user.email}</span>
                </p>
                <button
                  role="menuitem"
                  onClick={() => {
                    setMenuOpen(false);
                    router.push("/profile");
                  }}
                  className="flex w-full items-center gap-2 px-3 py-2 text-left text-sm text-text-secondary transition-colors hover:bg-accent/10 hover:text-ink"
                >
                  Profile
                </button>
                <button
                  role="menuitem"
                  onClick={logout}
                  className="w-full px-3 py-2 text-left text-sm text-text-secondary transition-colors hover:bg-signal-red/10 hover:text-signal-red-text"
                >
                  Log out
                </button>
              </div>
            )}
          </div>
        ) : (
          <Link href="/login" className="ml-auto rounded-md border border-edge px-3 py-1.5 text-xs text-mut transition-colors hover:text-ink lg:ml-0">
            Sign in
          </Link>
        )}
      </nav>
    </header>
  );
}