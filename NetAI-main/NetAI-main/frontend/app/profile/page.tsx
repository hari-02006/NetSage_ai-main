"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Activity, FolderOpen } from "lucide-react";
import { api, ApiError, type Profile } from "@/lib/api";
import Card from "@/components/Card";
import { MetaChip, StatusChip } from "@/components/Chip";
import { useAuthGate } from "@/components/useAuthGate";
import { getSession } from "@/lib/session";

const STATUS_TONE: Record<string, "green" | "amber" | "red" | "slate"> = {
  verified: "green",
  reviewed: "amber",
  conflict: "red",
  diagnosed: "green",
  draft: "slate",
};

export default function ProfilePage() {
  const checking = useAuthGate();
  const session = getSession();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setProfile(await api.myProfile());
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- async fetch on mount
    load();
  }, [load]);

  if (checking) return null;

  const user = session?.user;
  const initial = (user?.name || user?.email || "?").trim().charAt(0).toUpperCase();
  const statuses = profile ? Object.entries(profile.by_status).sort((a, b) => b[1] - a[1]) : [];

  return (
    <div className="fade-in mx-auto max-w-3xl space-y-4">
      <Card className="p-6">
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full border border-accent/40 bg-panel text-xl font-semibold text-signal-green-text">
            {initial}
          </div>
          <div className="min-w-0">
            <h1 className="page-title mb-0">{user?.name || "Your profile"}</h1>
            <p className="mono text-xs text-text-secondary">{user?.email}</p>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <StatTile icon={<Activity className="h-4 w-4 text-accent-text" />} label="Total cases" value={profile?.total_cases ?? 0} />
          {statuses.map(([s, n]) => (
            <StatTile key={s} icon={<FolderOpen className="h-4 w-4 text-text-secondary" />} label={s} value={n} />
          ))}
        </div>
      </Card>

      <Card className="p-4">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="section-title mb-0">Recent cases</h2>
          <Link href="/cases" className="text-xs text-accent-text hover:underline">All cases →</Link>
        </div>
        {error && <p className="text-sm text-signal-red-text">{error}</p>}
        {!profile && !error && <p className="text-sm text-text-secondary">Loading history…</p>}
        {profile && profile.recent_cases.length === 0 && (
          <p className="text-sm text-text-secondary">No cases yet — start one and it will appear here.</p>
        )}
        <ul className="space-y-1">
          {profile?.recent_cases.map((c) => (
            <li key={c.id}>
              <Link
                href={c.status === "draft" ? `/intake/${c.id}` : `/cases/${c.id}`}
                className="flex flex-wrap items-center gap-2 rounded border border-edge/60 bg-base px-3 py-2 transition-colors hover:border-accent/40"
              >
                <span className="mono text-[11px] text-text-secondary">{c.id.slice(0, 8)}</span>
                <span className="min-w-0 flex-1 truncate text-sm text-ink">{c.title}</span>
                <MetaChip label={c.severity} />
                {c.status !== "draft" && (
                  <StatusChip label={c.status} tone={STATUS_TONE[c.status] ?? "slate"} />
                )}
              </Link>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

function StatTile({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) {
  return (
    <div className="rounded-lg border border-edge bg-base px-3 py-2.5">
      <div className="mb-1 flex items-center gap-1.5 text-text-secondary">
        {icon}
        <span className="text-[11px] uppercase tracking-wide">{label}</span>
      </div>
      <p className="text-xl font-semibold text-ink">{value}</p>
    </div>
  );
}