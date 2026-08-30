"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useSession } from "@/lib/session";

/** Auth-aware HTM CTA per HOMEPAGE.md: logged-out users get
 *  `Start diagnosing →` (/signup) + `See how it works` (anchor to the
 *  workflow strip); logged-in users are routed straight to /cases. */
export default function HomeCta() {
  const router = useRouter();
  const [session] = useSession();

  useEffect(() => {
    if (!session) return;
    const t = setTimeout(() => router.replace("/cases"), 0);
    return () => clearTimeout(t);
  }, [session, router]);

  if (session) {
    return (
      <Link
        href="/cases"
        className="mt-6 inline-flex items-center gap-2 rounded-md bg-accent-primary px-4 py-2 text-sm font-semibold text-on-accent transition-colors hover:brightness-110"
      >
        Open the console →
      </Link>
    );
  }

  return (
    <div className="mt-6 flex flex-wrap items-center gap-3">
      <Link
        href="/signup"
        className="rounded-md bg-accent-primary px-4 py-2 text-sm font-semibold text-on-accent transition-colors hover:brightness-110"
      >
        Start diagnosing →
      </Link>
      <Link
        href="/#workflow"
        className="rounded-md border border-edge px-4 py-2 text-sm font-semibold text-text-secondary transition-colors hover:border-accent/50 hover:text-ink"
      >
        See how it works
      </Link>
    </div>
  );
}