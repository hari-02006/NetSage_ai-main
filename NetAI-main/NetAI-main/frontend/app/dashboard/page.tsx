"use client";

import { useEffect, useState } from "react";
import { Activity, AlertTriangle, CheckCircle2, Folder, ListChecks, ShieldCheck } from "lucide-react";
import { api, type EvidenceState, type Summary } from "@/lib/api";
import EvidenceChip from "@/components/EvidenceChip";
import Card from "@/components/Card";
import Skeleton from "@/components/Skeleton";
import { useAuthGate } from "@/components/useAuthGate";

function Tile({
  label,
  value,
  icon,
  tone = "text-ink",
}: {
  label: string;
  value: string | number;
  icon: React.ReactNode;
  tone?: string;
}) {
  return (
    <Card className="flex items-start justify-between p-3">
      <div>
        <p className="text-[11px] uppercase tracking-wide text-text-secondary">{label}</p>
        <p className={`mt-1 text-2xl font-semibold ${tone}`}>{value}</p>
      </div>
      <span className="text-accent-text" aria-hidden>
        {icon}
      </span>
    </Card>
  );
}

const CHIP_CYCLE: EvidenceState[] = ["observed", "inferred", "unknown"];

export default function DashboardPage() {
  const checking = useAuthGate();
  const [s, setS] = useState<Summary | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.summary().then(setS).catch((e) => setError(String(e)));
  }, []);

  if (checking) return null;
  if (error) return <p className="text-sm text-signal-red-text">{error}</p>;
  if (!s)
    return (
      <div className="fade-in" aria-busy="true">
        <div className="h-7 w-40 rounded bg-panel" />
        <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-20 p-3" />
          ))}
        </div>
        <div className="mt-4 grid items-start gap-4 lg:grid-cols-2">
          <Skeleton className="h-40 p-4" />
          <Skeleton className="h-40 p-4" />
        </div>
      </div>
    );

  const total = s.review_counts.accepted + s.review_counts.edited + s.review_counts.rejected;
  const dist = Object.entries(s.issue_type_distribution).sort((a, b) => b[1] - a[1]);

  return (
    <div className="fade-in">
      <h1 className="page-title">Dashboard</h1>
      <p className="mt-1 text-sm text-text-secondary">Agreement between the AI, the Python rules, and the evidence.</p>

      {s.total_diagnoses === 0 && (
        <Card className="mt-4 px-4 py-10 text-center">
          <p className="text-sm text-ink">No diagnoses yet.</p>
          <p className="mx-auto mt-1 max-w-sm text-sm text-text-secondary">
            Open a case and run a diagnosis to see AI and Python evidence side by side.
          </p>
        </Card>
      )}

      <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
        <Tile label="Total cases" value={s.total_cases} icon={<Folder className="h-4 w-4" />} />
        <Tile label="Diagnoses" value={s.total_diagnoses} icon={<Activity className="h-4 w-4" />} />
        <Tile
          label="AI agreement"
          value={`${Math.round(s.ai_agreement_rate * 100)}%`}
          tone={s.total_diagnoses ? "text-signal-green-text" : "text-text-secondary"}
          icon={<CheckCircle2 className="h-4 w-4" />}
        />
        <Tile label="Rule reviews" value={total} icon={<ListChecks className="h-4 w-4" />} />
        <Tile
          label="Verified fixes"
          value={s.verified_fixes}
          tone="text-text-secondary"
          icon={<ShieldCheck className="h-4 w-4" />}
        />
        <Tile
          label="Conflicts"
          value={s.conflicts}
          tone={s.conflicts > 0 ? "text-signal-red-text" : "text-ink"}
          icon={<AlertTriangle className="h-4 w-4" />}
        />
      </div>

      <div className="mt-4 grid items-start gap-4 lg:grid-cols-2">
        <Card className="p-4">
          <h2 className="section-title mb-3">Review outcomes</h2>
          {total === 0 ? (
            <p className="text-sm text-text-secondary">No diagnoses yet. Run a diagnosis to see AI + Python evidence for a case.</p>
          ) : (
            <>
              <div className="flex h-4 w-full overflow-hidden rounded border border-edge" role="img" aria-label="review outcome distribution">
                <div className="bg-signal-green" style={{ width: `${(s.review_counts.accepted / total) * 100}%` }} />
                <div className="bg-signal-amber" style={{ width: `${(s.review_counts.edited / total) * 100}%` }} />
                <div className="bg-signal-red" style={{ width: `${(s.review_counts.rejected / total) * 100}%` }} />
              </div>
              <ul className="mt-3 space-y-1 text-sm text-text-secondary">
                <li className="flex items-center gap-2"><span className="chip-dot chip-dot--observed" />Accepted <span className="mono ml-auto text-ink">{s.review_counts.accepted}</span></li>
                <li className="flex items-center gap-2"><span className="chip-dot chip-dot--inferred" />Edited <span className="mono ml-auto text-ink">{s.review_counts.edited}</span></li>
                <li className="flex items-center gap-2"><span className="chip-dot chip-dot--signal" />Rejected <span className="mono ml-auto text-ink">{s.review_counts.rejected}</span></li>
              </ul>
            </>
          )}
        </Card>

        <Card className="p-4">
          <h2 className="section-title mb-3">Issue-type distribution</h2>
          {dist.length === 0 ? (
            <p className="text-sm text-text-secondary">No diagnoses yet. Run a diagnosis to see AI + Python evidence for a case.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {dist.map(([k, n], i) => (
                <KeyEvent key={k} k={k} n={n} i={i} chips={CHIP_CYCLE} />
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function KeyEvent({ k, n, i, chips }: { k: string; n: number; i: number; chips: EvidenceState[] }) {
  return (
    <span className="flex items-center gap-1.5">
      <EvidenceChip type={chips[i % chips.length]} label={`${k} · ${n}`} />
    </span>
  );
}