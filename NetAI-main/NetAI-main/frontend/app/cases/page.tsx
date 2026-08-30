"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BookOpen, FolderOpen } from "lucide-react";
import { api, ApiError, type Case, type ReferenceCase } from "@/lib/api";
import EvidenceChip from "@/components/EvidenceChip";
import Card from "@/components/Card";
import { SkeletonRow } from "@/components/Skeleton";
import { MetaChip, StatusChip } from "@/components/Chip";
import { useAuthGate } from "@/components/useAuthGate";

const STATUS_TONE: Record<string, "green" | "amber" | "red" | "slate"> = {
  verified: "green",
  reviewed: "amber",
  conflict: "red",
  diagnosed: "green",
};

function ledClass(c: Case): string {
  if (c.status === "draft" && !c.symptom) return "led-hollow";
  if (c.status === "draft") return "led-pending";
  return "led-solid";
}

export default function CasesPage() {
  const checking = useAuthGate();
  const router = useRouter();
  const [cases, setCases] = useState<Case[]>([]);
  const [reference, setReference] = useState<ReferenceCase[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      setCases(await api.listCases());
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- async fetch on mount
    load();
    api.reference().then(setReference).catch(() => {});
  }, [load]);

  if (checking) return null;

  async function startChat() {
    setBusy(true);
    setError("");
    try {
      const { case_id } = await api.startIntake();
      router.push(`/intake/${case_id}`);
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fade-in">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="page-title">Cases</h1>
          <p className="mt-1 text-sm text-text-secondary">Raw evidence drives the verdict. Your review closes each case.</p>
        </div>
        <button
          onClick={startChat}
          disabled={busy}
          className="flex items-center gap-2 rounded-md bg-accent-primary px-3 py-1.5 text-sm font-semibold text-on-accent transition-colors hover:brightness-110 disabled:opacity-50"
        >
          {busy ? "Starting…" : "+ New case"}
        </button>
      </div>

      {error && (
        <p className="mb-4 rounded border border-signal-red/40 bg-signal-red/10 px-3 py-2 text-sm text-signal-red-text">
          {error}
        </p>
      )}

      {cases.length === 0 && !busy && (
        <Card className="px-4 py-10 text-center">
          <FolderOpen className="mx-auto mb-3 h-8 w-8 text-text-secondary" aria-hidden />
          <p className="text-sm text-ink">No cases logged.</p>
          <p className="mx-auto mt-1 max-w-sm text-sm text-text-secondary">
            Start one — a short chat collects symptom, topology, and show output before any Python rules or AI run.
          </p>
        </Card>
      )}

      {loading ? (
        <ul className="grid gap-3" aria-busy="true">
          {[0, 1, 2].map((i) => (
            <li key={i}>
              <Card className="p-0">
                <SkeletonRow />
              </Card>
            </li>
          ))}
        </ul>
      ) : (
        <ul className="grid gap-3">
          {cases.map((c) => (
          <li key={c.id}>
            <Card
              tilt
              className="transition-colors hover:border-accent/40"
            >
              <Link
                href={c.status === "draft" ? `/intake/${c.id}` : `/cases/${c.id}`}
                className="block px-4 py-3"
              >
                <div className="flex flex-wrap items-center gap-3">
                  <span className={`led-dot ${ledClass(c)}`} aria-label="evidence state" />
                  <span className="mono text-[11px] text-text-secondary">{c.id.slice(0, 8)}</span>
                  <span className="font-medium text-ink">{c.title}</span>
                  <span className="ml-auto flex items-center gap-2">
                    {c.status === "draft" ? (
                      <span className="mono text-[11px] uppercase tracking-wide text-accent-text">resume intake →</span>
                    ) : (
                      <>
                        <StatusChip label={c.status} tone={STATUS_TONE[c.status] ?? "slate"} />
                        <span className="mono text-[11px] uppercase tracking-wide text-text-secondary">{c.severity}</span>
                      </>
                    )}
                  </span>
                </div>
                <div className="mt-1 flex items-center gap-2 pl-6">
                  <EvidenceChip type={c.evidence_state ?? "unknown"} label={c.evidence_state ?? "draft"} />
                  <p className="line-clamp-2 text-sm text-text-secondary">
                    {c.symptom || "In intake — evidence is being collected."}
                  </p>
                </div>
              </Link>
            </Card>
          </li>
        ))}
        </ul>
      )}

      {reference.length > 0 && (
        <section className="mt-8">
          <div className="mb-2 flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-accent-text" aria-hidden />
            <h2 className="section-title mb-0">Reference playbook</h2>
          </div>
          <p className="mb-3 text-xs text-text-secondary">
            Read-only lab library — the Python rules and AI match these to your evidence when they diagnose.
          </p>
          <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {reference.map((r) => (
              <li key={r.case_id} className="flex flex-col gap-1.5 rounded-lg border border-edge/60 bg-base px-3 py-2.5">
                <div className="flex items-center gap-2">
                  <MetaChip label={r.concept} />
                  <span className="mono text-[11px] uppercase text-text-secondary">{r.severity}</span>
                </div>
                <p className="line-clamp-2 text-sm text-ink">{r.expected_fault}</p>
                <span className="mono truncate text-[11px] text-accent-text">{r.expected_next_command ?? ""}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}