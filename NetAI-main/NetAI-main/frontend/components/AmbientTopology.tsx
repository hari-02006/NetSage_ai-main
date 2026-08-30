"use client";

/** Ambient network-topology visual for the login/signup page (right column).
 *  Abstract nodes + Cisco-blue links with looping signal-green pulses.
 *  Slow rotation only; reduced-motion kills rotation/pulses globally.
 *  All colors come from CSS variables so light mode can re-skin it. */
export default function AmbientTopology() {
  const LINES: [number, number][] = [
    [60, 60], [340, 60], [60, 288], [340, 288],
  ];
  return (
    <div className="relative h-full min-h-[340px] select-none" style={{ cursor: "crosshair" }}>
      <svg viewBox="0 0 400 348" className="h-full w-full" role="img" aria-hidden>
        <g className="spin-slow" style={{ transformBox: "view-box", transformOrigin: "50% 50%" }}>
          {/* links */}
          {LINES.map(([x, y], i) => (
            <g key={i}>
              <line x1={200} y1={174} x2={x} y2={y} strokeWidth={1.5} style={{ stroke: "var(--ambient-line)" }} />
              <line className="trace-dash" x1={200} y1={174} x2={x} y2={y} strokeWidth={1.2} opacity={0.9} style={{ stroke: "var(--color-signal-green)" }} />
            </g>
          ))}
          {/* core router */}
          <g>
            <circle cx={200} cy={174} r={20} strokeWidth={1.5} fill="var(--color-bg-panel)" stroke="var(--color-accent-primary)" />
            <circle className="led-pulse" cx={200} cy={174} r={6} fill="var(--color-signal-green)" />
          </g>
          {/* leaf nodes */}
          {LINES.map(([x, y], i) => (
            <g key={`n${i}`}>
              <circle cx={x} cy={y} r={14} strokeWidth={1.2} opacity={0.9} fill="var(--color-bg-panel)" stroke="var(--color-accent-primary)" />
              <rect x={x - 3} y={y - 3} width={6} height={6} rx={1} opacity={0.75} fill="var(--color-signal-green)" />
            </g>
          ))}
        </g>
      </svg>
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0"
        style={{ background: "radial-gradient(80% 70% at 50% 50%, var(--ambient-glow), transparent 75%)" }}
      />
    </div>
  );
}