"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getSession } from "@/lib/session";

/**
 * Client-side route guard. Returns true while the redirect is in flight;
 * pages render nothing until then to avoid a flash of content.
 *
 * Session is read after mount (never during SSR/first render) to avoid
 * hydration mismatches: server and first client render both show "checking".
 */
export function useAuthGate(): boolean {
  const router = useRouter();
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const t = setTimeout(() => {
      const has = Boolean(getSession());
      if (!has) router.replace("/login");
      setChecking(!has);
    }, 0);
    return () => clearTimeout(t);
  }, [router]);

  return checking;
}