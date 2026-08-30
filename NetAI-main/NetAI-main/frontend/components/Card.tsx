"use client";

import { useEffect, useRef, type CSSProperties, type ReactNode } from "react";

/**
 * Reusable card surface with a restrained 3D tilt that follows the cursor
 * (max ~4deg), plus a soft radial highlight. Static elevation only under
 * prefers-reduced-motion.
 */
export default function Card({
  children,
  className = "",
  tilt = true,
}: {
  children: ReactNode;
  className?: string;
  tilt?: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || !tilt) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let raf = 0;
    const onMove = (e: PointerEvent) => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const r = el.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width - 0.5;
        const py = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = `perspective(800px) rotateX(${(-py * 7).toFixed(2)}deg) rotateY(${(px * 7).toFixed(2)}deg)`;
        el.style.setProperty("--mx", `${((e.clientX - r.left) / r.width) * 100}%`);
        el.style.setProperty("--my", `${((e.clientY - r.top) / r.height) * 100}%`);
        el.style.setProperty("--highlight-opacity", "1");
      });
    };
    const onLeave = () => {
      cancelAnimationFrame(raf);
      el.style.setProperty("--highlight-opacity", "0");
      el.style.transition = "transform 200ms ease-out";
      el.style.transform = "perspective(800px) rotateX(0deg) rotateY(0deg)";
      window.setTimeout(() => (el.style.transition = ""), 200);
    };
    el.addEventListener("pointermove", onMove);
    el.addEventListener("pointerleave", onLeave);
    return () => {
      el.removeEventListener("pointermove", onMove);
      el.removeEventListener("pointerleave", onLeave);
    };
  }, [tilt]);

  return (
    <div
      ref={ref}
      className={`card relative ${className}`}
      style={{ willChange: tilt ? "transform" : undefined }}
    >
      <span
        aria-hidden
        className="pointer-events-none absolute inset-0 rounded-[inherit]"
        style={{
          background:
            "radial-gradient(150px circle at var(--mx, 50%) var(--my, 0%), var(--card-tilt), transparent 70%)",
          opacity: "var(--highlight-opacity, 0)",
          transition: "opacity 200ms ease-out",
        } as CSSProperties}
      />
      {children}
    </div>
  );
}