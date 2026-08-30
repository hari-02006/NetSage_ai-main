import type { Metadata } from "next";
import EvidenceChip from "@/components/EvidenceChip";
import Footer from "@/components/Footer";

export const metadata: Metadata = {
  title: "About NetSage AI",
  description:
    "NetSage AI diagnoses Cisco Packet Tracer lab faults by combining deterministic network checks with LLM reasoning — every claim checked against the evidence that produced it.",
  openGraph: {
    title: "About NetSage AI",
    description:
      "A second opinion you can actually verify: deterministic checks + LLM reasoning, every claim traced to evidence, the human always responsible for the final decision.",
    type: "website",
  },
};

const EVIDENCE: { type: "observed" | "inferred" | "unknown"; label: string; desc: string }[] = [
  {
    type: "observed",
    label: "observed",
    desc: "Directly present in the show-command output or topology note you provided.",
  },
  {
    type: "inferred",
    label: "inferred",
    desc: "A reasonable conclusion drawn from observed evidence, clearly labeled as reasoning, not fact.",
  },
  {
    type: "unknown",
    label: "unknown",
    desc: "Needed to raise confidence, but not provided yet — NetSage AI will ask for the specific next command instead of guessing.",
  },
];

const AFTER_DIAGNOSIS = [
  "You accept, edit, or reject the diagnosis — edits and rejections are logged with your reasoning.",
  "You apply the fix manually in your lab environment.",
  "You record a verification result — did it actually work.",
  "The full case, from first symptom to verified fix, is kept as a timeline you can revisit.",
];

const STACK: [string, string][] = [
  ["Frontend", "Next.js, TypeScript, Tailwind CSS"],
  ["Backend", "FastAPI, Python, Pydantic"],
  ["Database / Auth", "Supabase (PostgreSQL, Row-Level Security)"],
  ["AI", "One LLM provider, called only from the backend"],
];

export default function AboutPage() {
  return (
    <div className="fade-in mx-auto max-w-3xl space-y-6">
      {/* PAGE HEADER */}
      <section className="card p-6 sm:p-8">
        <p className="mono text-xs uppercase tracking-widest text-accent-text">About NetSage AI</p>
        <h1 className="page-title mt-4">A second opinion you can actually verify.</h1>
        <p className="mt-4 text-sm leading-relaxed text-text-secondary">
          NetSage AI diagnoses Cisco Packet Tracer lab faults by combining deterministic network
          checks with LLM reasoning — and it&apos;s built so every claim it makes can be checked
          against the evidence that produced it.
        </p>
      </section>

      {/* CORE PRINCIPLE — the most prominent element on the page */}
      <section className="card px-6 py-12 text-center sm:py-14" aria-label="Core principle">
        <p className="mx-auto max-w-2xl text-3xl font-semibold leading-tight tracking-tight text-ink sm:text-4xl">
          &ldquo;AI assists troubleshooting. The human remains responsible for the final network
          decision.&rdquo;
        </p>
        <p className="mx-auto mt-6 max-w-xl text-sm leading-relaxed text-text-secondary">
          Nothing NetSage AI produces is applied automatically. No command is ever executed on your
          behalf. Every diagnosis ends with a human decision: accept, edit, or reject.
        </p>
      </section>

      {/* EVIDENCE DISCIPLINE — shows the evidence-chip system as-is */}
      <section className="card p-6 sm:p-8">
        <p className="section-title">Evidence, not vibes</p>
        <h2 className="page-title mt-2">Three ways a claim can be true.</h2>
        <ul className="mt-6 grid gap-4">
          {EVIDENCE.map((e) => (
            <li key={e.type} className="flex items-start gap-3">
              <span className="flex-none pt-0.5">
                <EvidenceChip type={e.type} label={e.label} />
              </span>
              <p className="text-sm leading-relaxed text-text-secondary">{e.desc}</p>
            </li>
          ))}
        </ul>
        <p className="mt-6 border-l-2 border-l-accent pl-4 text-sm leading-relaxed text-text-secondary">
          NetSage AI never fabricates command output. If the evidence isn&apos;t enough to be
          confident, it says so and tells you exactly what to check next.
        </p>
      </section>

      {/* DUAL-ENGINE REASONING */}
      <section className="card p-6 sm:p-8">
        <h2 className="page-title">Two independent engines, compared — not merged.</h2>
        <p className="mt-4 text-sm leading-relaxed text-text-secondary">
          A Python rule engine runs six deterministic checks — duplicate IP, wrong subnet mask,
          gateway mismatch, interface down, missing VLAN, and missing route — against your
          evidence instantly. Separately, the LLM reasons over the same evidence. The two are
          compared, not blended: if they agree, you see convergence; if they don&apos;t, you see an
          explicit &ldquo;Evidence Conflict — Human Review Required&rdquo; flag instead of one
          system silently overriding the other.
        </p>
      </section>

      {/* AFTER A DIAGNOSIS */}
      <section className="card p-6 sm:p-8">
        <h2 className="page-title">Review, fix, verify — in that order.</h2>
        <ol className="mt-4 list-decimal space-y-3 pl-5 text-sm leading-relaxed text-text-secondary">
          {AFTER_DIAGNOSIS.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </section>

      {/* THE STACK — quiet, factual, monospace values */}
      <section className="card p-6 sm:p-8">
        <h2 className="page-title">What it&apos;s built on.</h2>
        <ul className="mt-6 space-y-3">
          {STACK.map(([label, value]) => (
            <li
              key={label}
              className="flex flex-col gap-0.5 border-b border-edge/40 pb-2 sm:flex-row sm:items-baseline sm:justify-between"
            >
              <span className="text-sm text-text-secondary">{label}</span>
              <span className="mono text-sm text-ink sm:text-right">{value}</span>
            </li>
          ))}
        </ul>
        <p className="mt-5 text-sm leading-relaxed text-text-secondary">
          API keys never reach the browser. Every AI response is schema-validated before it&apos;s
          stored or shown to you.
        </p>
      </section>

      {/* WHO BUILT THIS / WHY */}
      <section className="card p-6 sm:p-8">
        <p className="text-sm leading-relaxed text-text-secondary">
          NetSage AI was built as a focused answer to a real problem: AI troubleshooting tools that
          sound confident but can&apos;t show their work. It&apos;s a working example of
          evidence-first AI reasoning applied to a concrete, verifiable domain — Cisco Packet
          Tracer lab networks — where every diagnosis can be checked against real command output
          instead of taken on faith.
        </p>
      </section>

      <Footer />
    </div>
  );
}