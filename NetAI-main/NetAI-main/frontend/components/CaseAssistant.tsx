"use client";

import { useEffect, useRef, useState } from "react";
import { MessageSquareText, Send } from "lucide-react";
import { api, ApiError } from "@/lib/api";

const QUICK = ["What should I do next?", "Why this root cause?", "Which rules failed?", "How do I verify the fix?"];

type Msg = { role: "user" | "assistant"; content: string };

export default function CaseAssistant({ caseId }: { caseId: string }) {
  const [msgs, setMsgs] = useState<Msg[]>([
    { role: "assistant", content: "Ask me anything about this case — I answer from its captured evidence only." },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [msgs, busy]);

  async function ask(question: string) {
    const q = question.trim();
    if (!q || busy) return;
    setMsgs((m) => [...m, { role: "user", content: q }]);
    setInput("");
    setBusy(true);
    setError("");
    try {
      const { answer } = await api.askAssistant(caseId, q);
      setMsgs((m) => [...m, { role: "assistant", content: answer }]);
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex h-72 flex-col rounded-lg border border-edge bg-panel/40">
      <div className="flex items-center gap-2 border-b border-edge px-3 py-2">
        <MessageSquareText className="h-4 w-4 text-accent-text" aria-hidden />
        <h2 className="mono text-[10px] uppercase tracking-widest text-text-secondary">Ask NetSage</h2>
        <span className="ml-auto text-[10px] text-text-secondary">answers grounded in this case only</span>
      </div>

      <div ref={scrollRef} className="flex-1 space-y-2 overflow-y-auto px-3 py-3">
        {msgs.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <p
              className={`max-w-[85%] rounded-lg px-3 py-1.5 text-sm ${
                m.role === "user"
                  ? "border border-signal-green/30 bg-signal-green/10 text-ink"
                  : "border border-edge bg-panel text-text-secondary"
              }`}
            >
              {m.content}
            </p>
          </div>
        ))}
        {busy && (
          <div className="flex justify-start">
            <span className="flex gap-1 rounded-lg border border-edge bg-panel px-3 py-2" aria-label="NetSage is thinking">
              <span className="thinking-dot inline-block h-1 w-1 rounded-full bg-accent" />
              <span className="thinking-dot inline-block h-1 w-1 rounded-full bg-accent" style={{ animationDelay: "0.15s" }} />
              <span className="thinking-dot inline-block h-1 w-1 rounded-full bg-accent" style={{ animationDelay: "0.3s" }} />
            </span>
          </div>
        )}
      </div>

      {error && <p className="px-3 text-xs text-signal-red-text">{error}</p>}

      <div className="flex flex-wrap gap-1.5 border-t border-edge px-3 py-1.5">
        {QUICK.map((q) => (
          <button
            key={q}
            onClick={() => ask(q)}
            disabled={busy}
            className="rounded-full border border-edge px-2 py-0.5 text-[11px] text-text-secondary transition-colors hover:border-accent/50 hover:text-ink disabled:opacity-40"
          >
            {q}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(input);
        }}
        className="flex gap-2 border-t border-edge px-3 py-2"
      >
        <input
          className="field flex-1 px-2 py-1.5 text-sm"
          placeholder="Ask about symptom, rules, next command…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={busy}
        />
        <button
          type="submit"
          disabled={busy || !input.trim()}
          className="flex items-center gap-1.5 rounded-md bg-accent-primary px-3 py-1.5 text-sm font-semibold text-on-accent transition-colors hover:brightness-110 disabled:opacity-50"
        >
          <Send className="h-3.5 w-3.5" aria-hidden /> Ask
        </button>
      </form>
    </div>
  );
}