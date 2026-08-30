import type { Metadata } from "next";
import Card from "@/components/Card";
import EvidenceChip from "@/components/EvidenceChip";
import HomeCta from "@/components/HomeCta";
import AmbientTopology from "@/components/AmbientTopology";
import Footer from "@/components/Footer";

export const metadata: Metadata = {
  title: "NetSage AI — Stop guessing why the lab isn't working",
  description:
    "NetSage AI pairs deterministic Python network checks with LLM reasoning to diagnose Cisco Packet Tracer lab faults — every claim traced to real show-command evidence, every fix reviewed and approved by you before anything changes.",
  openGraph: {
    title: "NetSage AI — Stop guessing why the lab isn't working",
    description:
      "Deterministic Python checks + LLM reasoning over real show-command evidence for Cisco Packet Tracer labs. Every claim observed, inferred, or unknown — the human decides.",
    type: "website",
  },
};

const WORKFLOW: { n: string; title: string; body: string }[] = [
  {
    n: "01",
    title: "Symptom + Evidence",
    body: "Describe what's broken. Paste the actual show-command output from the lab.",
  },
  {
    n: "02",
    title: "Python Rules",
    body: "Six deterministic checks run instantly: duplicate IP, wrong subnet mask, gateway mismatch, interface down, missing VLAN, missing route.",
  },
  {
    n: "03",
    title: "AI Diagnosis",
    body: "The LLM reasons over the same evidence, marking every claim as observed, inferred, or unknown — never inventing output it wasn't given.",
  },
  {
    n: "04",
    title: "Compare & Flag",
    body: "If Python and the AI disagree, it's surfaced as an explicit conflict, not silently resolved.",
  },
  {
    n: "05",
    title: "Human Review",
    body: "You accept, edit, or reject the diagnosis. Nothing is final until you say so.",
  },
  {
    n: "06",
    title: "Fix, Verify, Log",
    body: "Apply the fix manually, verify it, and it's recorded in the case timeline.",
  },
];

const PILLARS: { title: string; body: string }[] = [
  {
    title: "Evidence traceability",
    body: "Every root cause traces back to a specific line of show output or an explicitly marked inference. If the evidence isn't there, the AI says so — it doesn't fill the gap with a guess.",
  },
  {
    title: "Conflict detection",
    body: "Python and the AI reason independently. When they disagree, you see \"Evidence Conflict — Human Review Required\" instead of one system quietly overriding the other.",
  },
  {
    title: "Human-in-the-loop, always",
    body: "Accept, edit, or reject every diagnosis. No fix is ever applied automatically, and no command is ever executed on your behalf — you stay the engineer of record.",
  },
];

const AUDIENCE = [
  "CCNA / networking students diagnosing Packet Tracer lab faults",
  "Instructors reviewing how students reason through evidence",
  "Anyone troubleshooting a Cisco-style lab topology who wants a second opinion grounded in the actual evidence, not a guess",
];

/** Horizontal live-trace connector between workflow steps — same signature
 *  element as the diagnosis timeline (HOMEPAGE.md §4 / DESIGN.md §5). */
function StepConnector() {
  return (
    <svg width="28" height="8" viewBox="0 0 28 8" aria-hidden className="mx-1 shrink-0">
      <path d="M0 4 H28" className="trace-connector trace-dash" style={{ stroke: "var(--color-accent-primary)" }} />
      <circle cx="2" cy="4" r="1.6" style={{ fill: "var(--color-signal-green)" }} />
    </svg>
  );
}

export default function HomePage() {
  return (
    <div className="fade-in space-y-6">
      {/* HERO */}
      <section className="card grid items-center gap-8 p-6 sm:p-8 lg:grid-cols-2">
        <div>
          <p className="mono text-xs uppercase tracking-widest text-accent-text">
            Evidence-First Network Diagnosis
          </p>
          <h1 className="mt-4 text-4xl font-semibold leading-tight tracking-tight text-ink sm:text-5xl">
            Stop guessing why the lab isn&apos;t working.
          </h1>
          <p className="mt-4 max-w-xl text-base leading-relaxed text-text-secondary">
            NetSage AI pairs deterministic Python network checks with LLM reasoning to diagnose
            Cisco Packet Tracer lab faults — every claim traced to real show-command evidence,
            every fix reviewed and approved by you before anything changes.
          </p>
          <div className="mt-5 flex flex-wrap gap-2" aria-hidden>
            <EvidenceChip type="observed" label="observed" />
            <EvidenceChip type="inferred" label="inferred" />
            <EvidenceChip type="unknown" label="unknown" />
          </div>
          <HomeCta />
        </div>
        <div className="relative hidden min-h-[340px] lg:block">
          <AmbientTopology />
        </div>
      </section>

      {/* PROBLEM FRAMING — directly above the workflow */}
      <section className="card p-6 sm:p-7">
        <p className="border-l-2 border-l-accent pl-4 text-base leading-relaxed text-text-secondary">
          A broken VLAN, a missing route, a duplicate IP — the fault is somewhere in the show
          output, but finding it means reading CLI output line by line under a deadline. NetSage
          AI runs the deterministic checks instantly and reasons over what&apos;s left, so you
          spend your time deciding — not scanning.
        </p>
      </section>

      {/* HOW IT WORKS — workflow strip */}
      <section id="workflow" className="card scroll-mt-24 p-6 sm:p-7">
        <p className="section-title">The Workflow</p>
        <h2 className="page-title mt-2">Two engines. One decision. Always yours.</h2>
        <ol className="mt-8 flex flex-col sm:flex-row sm:flex-wrap sm:items-center sm:gap-y-4">
          {WORKFLOW.map((s, i) => (
            <li key={s.n} className="flex flex-col sm:flex-row sm:items-center">
              <div className="w-full rounded-lg border border-edge/60 bg-base px-3 py-3 sm:w-40">
                <p className="mono text-[10px] uppercase tracking-widest text-accent-text">{s.n}</p>
                <p className="mt-0.5 text-sm font-semibold text-ink">{s.title}</p>
                <p className="mt-1 text-xs leading-relaxed text-text-secondary">{s.body}</p>
              </div>
              {i < WORKFLOW.length - 1 && (
                <span className="hidden py-1 sm:block">
                  <StepConnector />
                </span>
              )}
            </li>
          ))}
        </ol>
      </section>

      {/* WHY DUAL-ENGINE — 3 tilt cards */}
      <section className="card p-6 sm:p-7">
        <p className="section-title">Why it&apos;s different</p>
        <h2 className="page-title mt-2">Built to be trusted, not just to sound confident.</h2>
        <div className="mt-8 grid gap-4 sm:grid-cols-3">
          {PILLARS.map((p) => (
            <Card key={p.title} className="p-5">
              <h3 className="text-sm font-semibold text-ink">{p.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-text-secondary">{p.body}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* WHO IT'S FOR */}
      <section className="card p-6 sm:p-7">
        <h2 className="page-title">Built for the lab, not the boardroom.</h2>
        <ul className="mt-6 grid gap-3">
          {AUDIENCE.map((a) => (
            <li key={a} className="flex items-start gap-3">
              <span className="chip-dot chip-dot--observed mt-1.5" aria-hidden />
              <span className="text-sm leading-relaxed text-text-secondary">{a}</span>
            </li>
          ))}
        </ul>
      </section>

      {/* RESPONSIBLE-AI — single centered line */}
      <section className="card px-6 py-10">
        <p className="mx-auto max-w-2xl text-center text-sm font-medium text-text-secondary">
          AI is advisory. A human is responsible for the final network decision.
        </p>
      </section>

      {/* FINAL CTA */}
      <section className="card mx-auto max-w-2xl p-6 text-center sm:p-8">
        <h2 className="page-title">Bring your next broken lab.</h2>
        <p className="mt-3 text-sm leading-relaxed text-text-secondary">
          Sign up, paste your evidence, and see what NetSage AI finds — then decide for yourself.
        </p>
        <HomeCta />
      </section>

      <Footer />
    </div>
  );
}