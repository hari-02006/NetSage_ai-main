import Link from "next/link";

/** Public pages footer: brand + primary links, then the required Cisco
 *  disclaimer verbatim. Legal text at text-sm / text-secondary keeps
 *  ~4.9:1 contrast on the navy base — never muted gray-on-gray. */
export default function Footer() {
  return (
    <footer className="mx-auto mt-20 w-full border-t border-edge/60 pb-2 pt-8">
      <div className="flex flex-col gap-3">
        <p className="mono flex flex-wrap items-center gap-x-2 text-[11px] uppercase tracking-widest text-text-secondary">
          <span className="text-ink">NetSage AI</span>
          <span aria-hidden>·</span>
          <Link href="/" className="transition-colors hover:text-ink">Home</Link>
          <span aria-hidden>·</span>
          <Link href="/about" className="transition-colors hover:text-ink">About</Link>
          <span aria-hidden>·</span>
          <Link href="/login" className="transition-colors hover:text-ink">Log in</Link>
        </p>
        <p className="max-w-2xl text-sm leading-relaxed text-text-secondary">
          NetSage AI is an independent project built for Cisco Packet Tracer lab environments. It is
          not affiliated with, endorsed by, or sponsored by Cisco Systems, Inc.
        </p>
      </div>
    </footer>
  );
}