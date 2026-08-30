import type { EvidenceState } from "@/lib/api";

type Tone = "green" | "amber" | "red" | "slate";

const STATUS_FILL: Record<Tone, { frame: string; dot: string }> = {
  green: { frame: "bg-signal-green/12 text-signal-green-text", dot: "bg-signal-green" },
  amber: { frame: "bg-signal-amber/12 text-signal-amber-text", dot: "bg-signal-amber" },
  red: { frame: "bg-signal-red/12 text-signal-red-text", dot: "bg-signal-red" },
  slate: { frame: "bg-signal-slate/20 text-signal-slate", dot: "bg-signal-slate" },
};

/** Status/outcome chip — filled, dot + label. Never decorative. */
export function StatusChip({ label, tone }: { label: string; tone: Tone }) {
  const t = STATUS_FILL[tone];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] leading-none ${t.frame}`}>
      <span className={`chip-dot ${t.dot}`} aria-hidden />
      {label}
    </span>
  );
}

/** Metadata chip — outlined, quiet; descriptive (concept, confidence, OSI). */
export function MetaChip({ label }: { label: string }) {
  return (
    <span className="mono inline-flex items-center rounded-full border border-edge px-2 py-0.5 text-[11px] leading-none text-mut">
      {label}
    </span>
  );
}

export const EVIDENCE_TONE: Record<EvidenceState, Tone> = {
  observed: "green",
  inferred: "amber",
  unknown: "slate",
};