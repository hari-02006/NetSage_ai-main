"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, ApiError, type ChatMessage } from "@/lib/api";
import { MetaChip } from "@/components/Chip";
import { useAuthGate } from "@/components/useAuthGate";

const STEP_LABELS = ["symptom", "topology_note", "show_outputs"];

export default function IntakeChat() {
  const checking = useAuthGate();
  const params = useParams<{ id: string }>();
  const caseId = params?.id as string;

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [phase, setPhase] = useState<"idle" | "running" | "done">("idle");
  const [summary, setSummary] = useState<{ root_cause: string; confidence: string } | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const answered = messages.filter((m) => m.role === "user").length;

  const runDiagnosis = useCallback(async () => {
    setPhase("running");
    setError("");
    try {
      const resp = await api.diagnose(caseId);
      setSummary({ root_cause: resp.diagnosis.root_cause, confidence: resp.diagnosis.confidence });
      setPhase("done");
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
      setPhase("idle");
    }
  }, [caseId]);

  const load = useCallback(async () => {
    try {
      const res = await api.intakeMessages(caseId);
      setMessages(res.messages);
      if (res.done) {
        // Already diagnosed (e.g. refresh or resume after completion) — show
        // the summary instead of re-running.
        const d = await api.getCase(caseId);
        if (d.diagnoses[0]) {
          setSummary({ root_cause: d.diagnoses[0].root_cause, confidence: d.diagnoses[0].confidence });
          setPhase("done");
        } else {
          await runDiagnosis();
        }
      }
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    }
  }, [caseId, runDiagnosis]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- async fetch on mount
    load();
  }, [load]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, phase, summary]);

  if (checking) return null;

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (busy || phase !== "idle" || !input.trim()) return;
    setBusy(true);
    setError("");
    try {
      const res = await api.sendIntake(caseId, input);
      setMessages(res.messages);
      setInput("");
      if (res.done) await runDiagnosis();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fade-in mx-auto flex h-[calc(100vh-8rem)] w-full max-w-2xl flex-col">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <h1 className="text-base font-semibold text-ink">New case intake</h1>
          <p className="text-xs text-text-secondary">
            Short chat to collect evidence. Garbage input is rejected — the AI never sees it.
          </p>
        </div>
        <div className="flex gap-1.5">
          {STEP_LABELS.map((s, i) => (
            <span
              key={s}
              className={`mono rounded-full border px-2 py-0.5 text-[10px] uppercase tracking-wide ${
                i < answered
                  ? "border-signal-green/50 text-signal-green-text"
                  : i === answered
                    ? "border-signal-amber/50 text-signal-amber-text"
                    : "border-edge text-text-secondary"
              }`}
            >
              {i + 1} · {s === "show_outputs" ? "show out" : s}
            </span>
          ))}
        </div>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto rounded-lg border border-edge bg-panel p-4">
        {error && <p className="rounded border border-signal-red/40 bg-signal-red/10 px-3 py-2 text-sm text-signal-red-text">{error}</p>}

        {messages.length === 0 && (
          <p className="text-sm text-text-secondary">Loading conversation…</p>
        )}

        {messages.map((m) => {
          const mine = m.role === "user";
          return (
            <div key={m.id} className={`flex ${mine ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[85%] rounded-lg border px-3 py-2 text-sm ${
                  mine
                    ? "border-signal-green/30 bg-signal-green/10 text-ink"
                    : "border-edge bg-panel text-ink"
                }`}
              >
                <p className="whitespace-pre-wrap">{m.content}</p>
              </div>
            </div>
          );
        })}

        {busy && (
          <div className="flex justify-start">
            <div className="flex items-center gap-1 rounded-lg border border-edge bg-panel px-3 py-2.5" aria-label="thinking">
              <span className="thinking-dot" />
              <span className="thinking-dot" />
              <span className="thinking-dot" />
            </div>
          </div>
        )}

        {phase === "running" && (
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-2 rounded-lg border border-accent/30 bg-panel px-3 py-2.5">
              <span className="mono text-[11px] text-text-secondary">Running Python rules and AI diagnosis now</span>
              <span className="thinking-dot" />
              <span className="thinking-dot" />
              <span className="thinking-dot" />
            </div>
            <Link
              href={`/cases/${caseId}`}
              className="rounded-md bg-accent-primary px-3 py-2 text-xs font-semibold text-on-accent transition-colors hover:brightness-110"
            >
              View case →
            </Link>
          </div>
        )}

        {phase === "done" && summary && (
          <div className="rise-in rounded-lg border border-signal-green/40 bg-signal-green/10 px-3 py-3">
            <div className="flex flex-wrap items-center gap-2">
              <p className="min-w-0 flex-1 text-sm text-ink">{summary.root_cause}</p>
              <MetaChip label={`conf ${summary.confidence}`} />
            </div>
            <Link
              href={`/cases/${caseId}`}
              className="mt-2 inline-flex items-center gap-1.5 rounded-md bg-accent-primary px-3 py-1.5 text-xs font-semibold text-on-accent transition-colors hover:brightness-110"
            >
              View case →
            </Link>
          </div>
        )}

        {error && phase === "idle" && answered >= STEP_LABELS.length && (
          <p className="flex flex-wrap items-center gap-2 text-xs text-signal-red-text">
            {error}
            <button onClick={runDiagnosis} className="rounded border border-signal-red/50 px-2 py-0.5 text-[11px] hover:bg-signal-red/10">
              Retry diagnosis
            </button>
          </p>
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={send} className="mt-3 flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={
            phase !== "idle"
              ? "Intake complete — analysis has finished."
              : "Type your answer here…"
          }
          disabled={busy || phase !== "idle"}
          className="field flex-1 px-3 py-2 text-sm placeholder:text-text-secondary/60 disabled:opacity-50"
          autoFocus
        />
        <button
          type="submit"
          disabled={busy || phase !== "idle" || !input.trim() || answered >= STEP_LABELS.length}
          className="rounded-md bg-accent-primary px-4 py-2 text-sm font-semibold text-on-accent transition-colors hover:brightness-110 disabled:opacity-50"
        >
          Send
        </button>
      </form>
      <p className="mt-2 text-center text-[11px] text-text-secondary">
        This chat only collects evidence — it won&apos;t answer troubleshooting questions. Analysis runs after all three answers, and every diagnosis still needs your review.
      </p>
    </div>
  );
}