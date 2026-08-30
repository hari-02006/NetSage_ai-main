"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import {
  api,
  ApiError,
  type CaseDetail,
  type RuleResult,
  type SimilarCase,
} from "@/lib/api";
import EvidenceChip from "@/components/EvidenceChip";
import Card from "@/components/Card";
import Skeleton from "@/components/Skeleton";
import { MetaChip, StatusChip } from "@/components/Chip";
import { useAuthGate } from "@/components/useAuthGate";
import CaseAssistant from "@/components/CaseAssistant";

const CONFLICT_TOKEN = "Evidence Conflict";

const EVIDENCE_STROKE: Record<string, string> = {
  observed: "var(--color-signal-green)",
  inferred: "var(--color-signal-amber)",
  unknown: "var(--color-signal-slate)",
};

/** Live-trace connector: animated wire from the shared spine into one evidence row. */
function TraceConnector({ color }: { color: string }) {
  return (
    <svg width="30" height="20" viewBox="0 0 30 20" className="mt-0.5 shrink-0" aria-hidden>
      <path d="M2 14 C 12 14 20 13 25 6" className="trace-connector trace-dash" fill="none" style={{ stroke: color }} />
      <circle cx="2" cy="14" r="2" style={{ fill: color }} />
    </svg>
  );
}

export default function CaseConsole() {
  const checking = useAuthGate();
  const params = useParams<{ id: string }>();
  const caseId = params?.id as string;

  const [detail, setDetail] = useState<CaseDetail | null>(null);
  const [similar, setSimilar] = useState<SimilarCase[]>([]);
  const [timeline, setTimeline] = useState<{ ts: string; type: string; detail: string }[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const [mode, setMode] = useState<"accept" | "edit" | "reject" | null>(null);
  const [comment, setComment] = useState("");
  const [editedRoot, setEditedRoot] = useState("");
  const [editedFix, setEditedFix] = useState("");

  const [vfCmd, setVfCmd] = useState("");
  const [vfResult, setVfResult] = useState("");
  const [vfSuccess, setVfSuccess] = useState(true);
  const [vfNotes, setVfNotes] = useState("");

  const load = useCallback(async () => {
    try {
      const d = await api.getCase(caseId);
      setDetail(d);
      setTimeline(await api.timeline(caseId));
      if (d.diagnoses[0]) {
        setEditedRoot(d.diagnoses[0].root_cause);
        setEditedFix((d.diagnoses[0].fix_steps ?? []).join("\n"));
      }
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    }
  }, [caseId]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- async fetch on mount
    load();
  }, [load]);

  const diagnosis = detail?.diagnoses[0];
  const isConflict = diagnosis?.safety_note?.includes(CONFLICT_TOKEN);

  async function runDiagnosis() {
    setBusy(true);
    setError("");
    try {
      const resp = await api.diagnose(caseId);
      setSimilar(resp.similar_cases);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  const intakeDone = useSearchParams().get("intake") === "done";
  const autoRan = useRef(false);

  useEffect(() => {
    if (intakeDone && detail && !detail.diagnoses.length && !autoRan.current && !busy) {
      autoRan.current = true;
      runDiagnosis();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- single-shot auto-run after intake
  }, [intakeDone, detail, busy]);

  async function submitReview() {
    if (!diagnosis) return;
    if ((mode === "edit" || mode === "reject") && !comment.trim()) {
      setError("Edit and Reject require a written comment before submitting.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const fixSteps = editedFix.split("\n").map((s) => s.trim()).filter(Boolean);
      await api.review(diagnosis.id, mode ?? "accept", comment.trim(),
        mode === "edit" ? editedRoot.trim() : undefined,
        mode === "edit" && fixSteps.length ? fixSteps : undefined);
      setMode(null);
      setComment("");
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function submitVerify() {
    setBusy(true);
    setError("");
    try {
      await api.verify(caseId, {
        verification_command: vfCmd,
        result: vfResult,
        success: vfSuccess,
        notes: vfNotes || undefined,
      });
      setVfCmd(""); setVfResult(""); setVfNotes("");
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  if (checking) return null;

  if (!detail) {
    return (
      <div className="fade-in grid items-start gap-4 lg:grid-cols-2" aria-busy="true">
        <Skeleton className="h-80 p-4" />
        <Skeleton className="h-80 p-4" />
      </div>
    );
  }

  return (
    <div className="fade-in grid gap-4">
      {isConflict && (
        <div className="rise-in flex items-center gap-2 rounded-lg border border-signal-red/50 bg-signal-red/10 px-4 py-3 text-sm font-medium text-signal-red-text">
          <span className="led-dot led-solid bg-signal-red" aria-hidden />
          {CONFLICT_TOKEN} — the AI diagnosis and the Python rule engine findings disagree. Do not accept without human investigation.
        </div>
      )}
      {error && <p className="rounded border border-signal-red/40 bg-signal-red/10 px-3 py-2 text-sm text-signal-red-text">{error}</p>}

      <div className="grid items-start gap-4 lg:grid-cols-2">
        {/* LEFT: case + evidence */}
        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="font-semibold text-ink">{detail.title}</h2>
            <div className="flex flex-wrap items-center gap-2">
              <MetaChip label={detail.severity} />
              {detail.status !== "draft" && (
                <StatusChip
                  label={detail.status}
                  tone={detail.status === "conflict" ? "red" : detail.status === "reviewed" ? "amber" : "green"}
                />
              )}
            </div>
          </div>
          <h3 className="section-title mb-1">Symptom</h3>
          <p className="mb-4 text-sm text-text-secondary">{detail.symptom}</p>
          {detail.topology_note && (
            <>
              <h3 className="section-title mb-1">Topology</h3>
              <p className="mb-4 text-sm text-text-secondary">{detail.topology_note}</p>
            </>
          )}
          {detail.show_outputs && (
            <>
              <h3 className="section-title mb-1">Show evidence</h3>
              <pre className="code mb-4 rounded border border-edge bg-base p-3 text-xs text-signal-green-text">{detail.show_outputs}</pre>
            </>
          )}
          {similar.length > 0 && (
            <>
              <h3 className="section-title mb-1">Similar dataset cases</h3>
              <ul className="mb-4 space-y-1 text-sm">
                {similar.map((s) => (
                  <li key={s.case_id} className="rounded border border-edge bg-base px-2 py-1.5">
                    <span className="mono text-xs text-text-secondary">{s.case_id}</span>{" "}
                    <MetaChip label={s.concept} />
                    <span className="block text-text-secondary">{s.expected_fault}</span>
                  </li>
                ))}
              </ul>
            </>
          )}
          <h3 className="section-title mb-1">Timeline</h3>
          <ol className="space-y-1 text-xs text-text-secondary">
            {timeline.map((t, i) => (
              <li key={i} className="flex gap-2">
                <span className="mono shrink-0 text-text-secondary">{(t.ts || "").slice(11, 19)}</span>
                <span className="shrink-0 text-signal-green-text">{t.type}</span>
                <span className="min-w-0 truncate">{t.detail}</span>
              </li>
            ))}
          </ol>
        </Card>

        {/* RIGHT: AI diagnosis */}
        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="font-semibold text-ink">AI Diagnosis</h2>
            {diagnosis && (
              <div className="flex flex-wrap items-center gap-2">
                <MetaChip label={diagnosis.concept} />
                <MetaChip label={`conf ${diagnosis.confidence}`} />
                <MetaChip label={diagnosis.osi_layer} />
              </div>
            )}
          </div>

          {!diagnosis ? (
            <div className="flex h-full flex-col items-center justify-center gap-3 py-10 text-center">
              <p className="text-sm text-text-secondary">No diagnosis yet — run the Python rules + AI pipeline.</p>
              <button
                onClick={runDiagnosis}
                disabled={busy}
                className="rounded-md bg-accent-primary px-4 py-2 text-sm font-semibold text-on-accent transition-colors hover:brightness-110 disabled:opacity-50"
              >
                {busy ? "Diagnosing…" : "Run diagnosis"}
              </button>
            </div>
          ) : (
            <div className="rise-in space-y-4 text-sm">
              <div>
                <h3 className="section-title mb-1">Root cause</h3>
                <p className="font-medium text-ink">{diagnosis.root_cause}</p>
                <div aria-hidden className="mt-2 flex items-center gap-2">
                  <span className="h-px w-10 bg-linear-to-r from-transparent to-accent" />
                  <span className="mono text-[10px] uppercase tracking-widest text-text-secondary">evidentiary trace</span>
                  <span className="h-px flex-1 bg-linear-to-r from-accent/50 to-transparent" />
                </div>
              </div>
              <div className="border-t border-edge pt-3">
                <h3 className="section-title mb-1">Confidence reason</h3>
                <p className="text-text-secondary">{diagnosis.confidence_reason}</p>
              </div>

              <div className="border-t border-edge pt-3">
                <h3 className="section-title mb-2">Evidence references</h3>
                <ul className="mt-2 space-y-1.5">
                  {diagnosis.evidence.map((e, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <TraceConnector color={EVIDENCE_STROKE[e.type] ?? "var(--color-signal-slate)"} />
                      <EvidenceChip type={e.type} label={e.type} />
                      <span className="pt-px text-text-secondary">{e.detail}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {diagnosis.missing_evidence.length > 0 && (
                <div className="border-t border-edge pt-3">
                  <h3 className="section-title mb-1">Missing evidence</h3>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {diagnosis.missing_evidence.map((m, i) => (
                      <EvidenceChip key={i} type="unknown" label={m} />
                    ))}
                  </div>
                </div>
              )}

              <div className="border-l-2 border-l-accent bg-base py-3 pl-3 pr-3">
                <div className="mb-1 flex items-center gap-2">
                  <span className="led-dot led-pending inline-block bg-signal-green" aria-hidden />
                  <h3 className="mono text-[10px] uppercase tracking-widest text-accent-text">Next best command</h3>
                </div>
                <p className="code text-ink">{diagnosis.next_command}</p>
                <p className="mt-1 text-xs text-text-secondary">{diagnosis.next_command_reason}</p>
              </div>

              <div className="border-t border-edge pt-3">
                <h3 className="section-title mb-1">Recommended fix steps</h3>
                <ol className="list-inside list-decimal space-y-1 text-text-secondary">
                  {diagnosis.fix_steps.map((f, i) => <li key={i}>{f}</li>)}
                </ol>
              </div>
              <div className="border-t border-edge pt-3">
                <h3 className="section-title mb-1">Verification steps</h3>
                <ol className="list-inside list-decimal space-y-1 text-text-secondary">
                  {diagnosis.verification_steps.map((v, i) => <li key={i}>{v}</li>)}
                </ol>
              </div>
              {diagnosis.alternative_causes.length > 0 && (
                <div className="border-t border-edge pt-3">
                  <h3 className="section-title mb-1">Alternative causes</h3>
                  <ul className="list-inside list-disc space-y-1 text-text-secondary">
                    {diagnosis.alternative_causes.map((a, i) => <li key={i}>{a}</li>)}
                  </ul>
                </div>
              )}
              <p className="rounded border border-edge bg-base px-3 py-2 text-xs text-text-secondary">{diagnosis.safety_note}</p>
            </div>
          )}
        </Card>
      </div>

      {/* ASSISTANT: case-aware Q&A, docked */}
      <CaseAssistant caseId={caseId} />

      {/* BOTTOM: rule findings + review */}
      <Card className="p-4">
        <h2 className="section-title mb-3">Python Rule Findings</h2>
        <RuleTable results={detail.rule_results} />
        {diagnosis && <ReviewControls {...{ mode, setMode, comment, setComment, editedRoot, setEditedRoot, editedFix, setEditedFix, submitReview, busy }} />}
      </Card>

      {(detail.status === "reviewed" || detail.status === "verified") && (
        <Card className="p-4">
          <h2 className="section-title mb-3">Verification</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <input className="field mono px-2 py-1.5 text-sm" placeholder="Verification command (e.g. show ip route)" value={vfCmd} onChange={(e) => setVfCmd(e.target.value)} />
            <input className="field px-2 py-1.5 text-sm" placeholder="Result" value={vfResult} onChange={(e) => setVfResult(e.target.value)} />
          </div>
          <label className="mt-2 flex items-center gap-2 text-sm text-text-secondary">
            <input type="checkbox" checked={vfSuccess} onChange={(e) => setVfSuccess(e.target.checked)} /> Fix verified (success)
          </label>
          <input className="field mt-2 w-full px-2 py-1.5 text-sm" placeholder="Notes" value={vfNotes} onChange={(e) => setVfNotes(e.target.value)} />
          <button onClick={submitVerify} disabled={busy || !vfCmd} className="mt-3 rounded-md bg-accent-primary px-4 py-1.5 text-sm font-semibold text-on-accent transition-colors hover:brightness-110 disabled:opacity-50">
            {busy ? "Saving…" : "Record verification"}
          </button>
        </Card>
      )}
    </div>
  );
}

function RuleTable({ results }: { results: RuleResult[] }) {
  return (
    <table className="w-full text-left text-sm">
      <thead>
        <tr className="border-b border-edge text-xs uppercase tracking-wide text-text-secondary">
          <th className="py-2 pr-2">Rule</th>
          <th className="py-2 pr-2 text-right">Status</th>
          <th className="py-2 pr-2">Severity</th>
          <th className="py-2">Evidence</th>
        </tr>
      </thead>
      <tbody>
        {results.map((r) => (
          <tr key={r.rule_name} className="border-b border-edge/50 transition-colors hover:bg-signal-slate/5">
            <td className="py-2 pr-2">
              <span className="mono text-ink">{r.rule_name}</span>
            </td>
            <td className="py-2 pr-2 text-right">
              <StatusChip label={r.status} tone={r.status === "fail" ? "red" : "green"} />
            </td>
            <td className="py-2 pr-2 text-text-secondary">{r.severity}</td>
            <td className="py-2 text-text-secondary">{r.evidence}</td>
          </tr>
        ))}
        {results.length === 0 && (
          <tr><td colSpan={4} className="py-2 text-text-secondary">No rules have run yet.</td></tr>
        )}
      </tbody>
    </table>
  );
}

const REVIEW_BTN: Record<"accept" | "edit" | "reject", (active: boolean) => string> = {
  accept: (a) =>
    `rounded-md bg-signal-green px-4 py-1.5 text-sm font-semibold text-on-accent transition-all ${
      a ? "ring-2 ring-signal-green/50 brightness-110" : "opacity-90 hover:brightness-110"
    }`,
  edit: (a) =>
    `rounded-md border border-signal-amber/60 px-4 py-1.5 text-sm font-semibold text-signal-amber-text transition-colors ${
      a ? "bg-signal-amber/15" : "hover:bg-signal-amber/10"
    }`,
  reject: (a) =>
    `rounded-md border border-signal-red/60 px-4 py-1.5 text-sm font-semibold text-signal-red-text transition-colors ${
      a ? "bg-signal-red/15" : "hover:bg-signal-red/10"
    }`,
};

function ReviewControls(props: {
  mode: "accept" | "edit" | "reject" | null;
  setMode: (m: "accept" | "edit" | "reject" | null) => void;
  comment: string;
  setComment: (s: string) => void;
  editedRoot: string;
  setEditedRoot: (s: string) => void;
  editedFix: string;
  setEditedFix: (s: string) => void;
  submitReview: () => void;
  busy: boolean;
}) {
  const { mode, setMode, comment, setComment, editedRoot, setEditedRoot, editedFix, setEditedFix, submitReview, busy } = props;
  return (
    <div className="mt-4 border-t border-edge pt-4">
      <h3 className="mb-2 font-semibold text-ink">Human review</h3>
      <div className="mb-3 flex gap-2">
        {(["accept", "edit", "reject"] as const).map((m) => (
          <button
            key={m}
            onClick={() => setMode(mode === m ? null : m)}
            className={REVIEW_BTN[m](mode === m)}
          >
            {m === "accept" ? "Accept" : m === "edit" ? "Edit" : "Reject"}
          </button>
        ))}
      </div>
      {mode === "edit" && (
        <div className="mb-3 grid gap-3">
          <label className="grid gap-1 text-xs text-text-secondary">
            Edited root cause
            <textarea rows={2} className="field px-2 py-1.5 text-sm" value={editedRoot} onChange={(e) => setEditedRoot(e.target.value)} />
          </label>
          <label className="grid gap-1 text-xs text-text-secondary">
            Edited fix steps (one per line)
            <textarea rows={3} className="field px-2 py-1.5 text-sm" value={editedFix} onChange={(e) => setEditedFix(e.target.value)} />
          </label>
        </div>
      )}
      {mode && (
        <label className="mb-3 grid gap-1 text-xs text-text-secondary">
          {mode === "accept" ? "Comment (optional)" : "Written comment (required for Edit/Reject)"}
          <textarea rows={2} className="field px-2 py-1.5 text-sm" value={comment} onChange={(e) => setComment(e.target.value)} />
        </label>
      )}
      {mode && (
        <button
          onClick={submitReview}
          disabled={busy}
          className="rounded-md bg-ink px-4 py-1.5 text-sm font-semibold text-on-accent transition-all hover:brightness-110 disabled:opacity-50"
        >
          {busy ? "Submitting…" : `Submit ${mode}`}
        </button>
      )}
    </div>
  );
}