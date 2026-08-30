"use client";

import { useEffect } from "react";
import Card from "@/components/Card";

/** Root error boundary — styled fallback instead of a blank screen or stack. */
export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    // Server-side errors log on the host; this is the client-side breadcrumb.
    console.error("Unhandled UI error:", error);
  }, [error]);

  return (
    <div className="fade-in mx-auto grid min-h-[60vh] max-w-md place-items-center" role="alert">
      <Card className="w-full p-8 text-center">
        <span className="led-dot led-solid mx-auto block bg-signal-red" aria-hidden />
        <h1 className="page-title mt-4">Something went wrong</h1>
        <p className="mt-2 text-sm text-text-secondary">
          The console hit an unexpected error. Nothing was lost — your cases are stored server-side.
        </p>
        <button
          onClick={reset}
          className="mt-6 rounded-md bg-accent-primary px-4 py-2 text-sm font-semibold text-on-accent transition-colors hover:brightness-110"
        >
          Try again
        </button>
      </Card>
    </div>
  );
}