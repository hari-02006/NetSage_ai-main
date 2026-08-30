"use client";

import Link from "next/link";
import { useSession } from "@/lib/session";
import Card from "@/components/Card";

export default function NotFound() {
  const [session] = useSession();
  const home = session ? "/cases" : "/";
  return (
    <div className="fade-in mx-auto grid min-h-[60vh] max-w-md place-items-center">
      <Card className="w-full p-8 text-center">
        <span className="led-dot led-pending mx-auto block bg-signal-green" aria-hidden />
        <h1 className="page-title mt-4">Lost packet</h1>
        <p className="mt-2 text-sm text-text-secondary">This page was not delivered. Routing table didn’t match.</p>
        <Link
          href={home}
          className="mt-6 inline-flex items-center gap-2 rounded-md bg-accent-primary px-4 py-2 text-sm font-semibold text-on-accent transition-colors hover:brightness-110"
        >
          Back to {session ? "Cases" : "Home"}
        </Link>
      </Card>
    </div>
  );
}