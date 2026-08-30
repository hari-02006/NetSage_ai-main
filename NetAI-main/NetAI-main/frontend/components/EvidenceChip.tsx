import type { EvidenceState } from "@/lib/api";

const TONE: Record<EvidenceState, { dot: string; frame: string }> & { signal: { dot: string; frame: string } } = {
  observed: { dot: "chip-dot--observed", frame: "border-obs/40 text-signal-green-text" },
  inferred: { dot: "chip-dot--inferred", frame: "border-inf/40 text-signal-amber-text" },
  unknown: { dot: "chip-dot--unknown", frame: "border-unk/50 text-unk" },
  signal: { dot: "chip-dot--signal", frame: "border-signal/50 text-signal-red-text" },
};

/**
 * Signature element: colored dot + monospace label. Used everywhere evidence
 * appears so trust-classification reads at a glance.
 */
export default function EvidenceChip({
  type,
  label,
}: {
  type: EvidenceState | keyof typeof TONE;
  label: string;
}) {
  const t = TONE[type as keyof typeof TONE] ?? TONE.unknown;
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] leading-none ${t.frame}`}
    >
      <span className={`chip-dot ${t.dot}`} aria-hidden />
      <span className="mono">{label}</span>
    </span>
  );
}