"""Rule 4: Interface down - an interface is administratively or physically down."""
import re

DOWN_PATTERNS = [
    re.compile(r"administratively\s+down", re.I),
    re.compile(r"\bdown\s*/\s*down\b", re.I),
    re.compile(r"\bnotconnect\b", re.I),
    re.compile(r"(?:line\s+protocol\s+)?down\b", re.I),
    re.compile(r"\bdisabled\b", re.I),
    re.compile(r"(?<!no\s)\bshutdown\b", re.I),
]


def analyze(show_outputs: str, _topology_note: str) -> dict:
    hits = []
    for pat in DOWN_PATTERNS:
        for m in pat.finditer(show_outputs):
            snippet = show_outputs[max(0, m.start() - 30):m.end() + 10].strip()
            hits.append((pat.pattern, snippet))

    if hits:
        unique = sorted({s for _, s in hits})
        return {"rule_name": "interface_down", "status": "fail", "severity": "high",
                "evidence": "; ".join(unique)[:400],
                "details": {"down_signals": [h[1] for h in hits]}}
    return {"rule_name": "interface_down", "status": "pass", "severity": "info",
            "evidence": "No interface reported down", "details": {}}