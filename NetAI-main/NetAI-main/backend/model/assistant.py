"""Case-aware assistant: answers questions about a specific case.

Works without an LLM key (deterministic, keyword-routed, grounded only in the
case's own evidence/rules/diagnosis). When LLM_API_KEY is set it uses the real
model with the same grounded context. It never makes up facts not in the case.
"""
import re

from config import REAL_LLM
from model import llm

_SYSTEM = (
    "You are NetSage AI, embedded in a network-troubleshooting console. Answer "
    "only from the provided case facts (symptom, topology, failed checks, "
    "diagnosis). Never invent evidence. Keep answers under 120 words. This "
    "console is evidence-first: a human must review before any fix."
)


def build_context(case: dict, rule_results: list[dict], diagnosis: dict | None) -> str:
    fails = [r for r in rule_results if r.get("status") == "fail"]
    lines = [f"case title: {case.get('title')}",
             f"symptom: {case.get('symptom') or 'not collected yet'}",
             f"topology: {case.get('topology_note') or 'not collected yet'}"]
    lines.append("failed checks: " + (", ".join(f"{r.get('rule_name')} ({r.get('evidence')})" for r in fails) or "none"))
    if diagnosis:
        lines += [f"diagnosis root cause: {diagnosis.get('root_cause')}",
                  f"confidence: {diagnosis.get('confidence')}",
                  f"next best command: {diagnosis.get('next_command')}"]
    else:
        lines.append("diagnosis: not run yet")
    return "\n".join(lines)


def answer(question: str, case: dict, rule_results: list[dict], diagnosis: dict | None) -> str:
    if REAL_LLM:
        try:
            messages = [{"role": "system", "content": _SYSTEM},
                        {"role": "user", "content": f"Case facts:\n{build_context(case, rule_results, diagnosis)}\n\nQuestion: {question}"}]
            return llm.complete(messages)
        except Exception:  # noqa: BLE001 — real provider down: fall back to grounded mock
            pass
    return _mock_answer(question, case, rule_results, diagnosis)


def _mock_answer(question: str, case: dict, rule_results: list[dict], diagnosis: dict | None) -> str:
    q = question.lower()
    fails = [r for r in rule_results if r.get("status") == "fail"]
    if not diagnosis:
        return ("This case has no AI diagnosis yet. The evidence-first flow collects "
                "symptom, topology, and show output first — then I run the Python rules "
                "+ AI pipeline and you review the verdict. Anything captured so far lives "
                "in the transcript; run the diagnosis to get the analysis.")
    if any(k in q for k in ("next", "what should i do", "how do i fix", "fix")):
        steps = diagnosis.get("fix_steps") or []
        head = f"For this case the recommended fix is: {steps[0]}" if steps else diagnosis["root_cause"]
        return head + (f" Then verify with `{diagnosis.get('next_command')}` and "
                       f"`{diagnosis.get('verification_steps', ['the listed verification steps'])[0]}` "
                       if diagnosis.get("next_command") else ". ") + \
            "The verdict still needs a human review before anything is applied."
    if any(k in q for k in ("why", "root cause", "confidence", "reason", "sure")):
        return f"Root cause: {diagnosis['root_cause']} — {diagnosis.get('confidence_reason') or ''} Confidence is {diagnosis['confidence']} by the schema's own honesty rules."
    if any(k in q for k in ("rule", "check", "which", "evidence")):
        if fails:
            body = "; ".join(f"{r['rule_name']} -> FAIL ({r['evidence']})" for r in fails)
        else:
            body = "all six Python checks passed"
        return f"The rule engine findings: {body}. The diagnosis leans on these plus the supplied show output."
    if any(k in q for k in ("verify", "confirm", "test")):
        return "Follow the verification steps from the diagnosis: " + \
               ("; ".join(diagnosis.get("verification_steps") or ["re-run the relevant show command"]))
    if any(k in q for k in ("not sure", "what happens", "hello", "hi")):
        return ("I'm grounded in this case only: symptom, topology, failed checks, and the diagnosis. "
                "Ask me what to do next, why the root cause, which rules failed, or how to verify the fix.")
    return ("I only reason from this case's captured evidence. Ask about the next best command, "
            "the root cause or confidence, which rules failed, or how to verify a fix.")