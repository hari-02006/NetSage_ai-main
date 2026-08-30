"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { useSession } from "@/lib/session";
import Card from "@/components/Card";

const AmbientTopology = dynamic(() => import("@/components/AmbientTopology"), { ssr: false });

export default function SignupPage() {
  const router = useRouter();
  const [session, update] = useSession();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (session) router.replace("/cases");
  }, [session, router]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api.signup(email.trim(), password, name.trim() || undefined);
      update(res);
      router.push("/cases");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fade-in mx-auto grid w-full max-w-4xl items-center gap-8 lg:grid-cols-2">
      <div className="w-full max-w-sm justify-self-center lg:justify-self-end">
        <div className="mb-6 flex items-center gap-2">
          <span className="led-pulse inline-block h-2.5 w-2.5 rounded-full bg-signal-green" aria-hidden />
          <h1 className="text-base font-semibold text-ink">Create reviewer account</h1>
        </div>
        <p className="mb-5 text-xs text-text-secondary"></p>

        <Card className="p-6">
          <form onSubmit={submit} className="grid gap-4">
            <label className="grid gap-1.5 text-sm">
              <span className="text-text-secondary">Name</span>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="field px-3 py-2 placeholder:text-text-secondary/60"
                placeholder="Network reviewer"
              />
            </label>
            <label className="grid gap-1.5 text-sm">
              <span className="text-text-secondary">Email</span>
              <input
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="field px-3 py-2"
              />
            </label>
            <label className="grid gap-1.5 text-sm">
              <span className="text-text-secondary">Password</span>
              <input
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="field px-3 py-2"
                placeholder="At least 8 characters"
              />
            </label>

            {error && <p className="rounded border border-signal-red/40 bg-signal-red/10 px-3 py-2 text-xs text-signal-red-text">{error}</p>}

            <button
              type="submit"
              disabled={busy || !email || password.length < 8}
              className="flex w-full items-center justify-center gap-2 rounded-md bg-accent-primary px-4 py-2 text-sm font-semibold text-on-accent transition-colors hover:brightness-110 disabled:opacity-50"
            >
              {busy && <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-base border-t-transparent" aria-hidden />}
              {busy ? "Creating…" : "Create account"}
            </button>
          </form>

          <div className="mt-5 border-t border-edge pt-4 text-xs text-text-secondary">
            <p>
              Already have an account?{" "}
              <Link href="/login" className="text-ink underline underline-offset-2 transition-colors hover:text-accent-text">
                Sign in
              </Link>
            </p>
          </div>
        </Card>
      </div>

      <div className="hidden h-full min-h-[420px] lg:block">
        <AmbientTopology />
      </div>
    </div>
  );
}
