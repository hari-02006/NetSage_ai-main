"""Export the Responsible-AI log (reviews with comments) to a readable markdown
file: backend/data/responsible_ai_log.md.  Run: python -m tests.export_log"""
import json
from pathlib import Path

from db import repo

OUT = Path(__file__).resolve().parent.parent / "data" / "responsible_ai_log.md"
CASES = {c["id"]: c for c in repo.list_cases()}
DIAGS = {d["id"]: d for d in repo.list_diagnoses()}


def main():
    lines = ["# NetSage AI — Responsible-AI Review Log", ""]
    corrected = 0
    for rv in repo.list_reviews():
        diag = DIAGS.get(rv.get("diagnosis_id"), {})
        case = CASES.get(diag.get("case_id"), {})
        decision = rv.get("decision")
        if decision in ("edit", "reject"):
            corrected += 1
        lines.append(f"## {case.get('title', '?')} — {decision.upper()}")
        lines.append(f"- AI concept: `{diag.get('concept')}` | confidence: {diag.get('confidence')}")
        lines.append(f"- Reviewer comment: *{(rv.get('reviewer_comment') or '').strip()}*")
        if rv.get("edited_root_cause"):
            lines.append(f"- Edited root cause: {rv.get('edited_root_cause')}")
        if rv.get("edited_fix_steps"):
            steps = rv.get("edited_fix_steps")
            if isinstance(steps, str):
                steps = json.loads(steps)
            lines.append(f"- Edited fix steps: {steps}")
        if "Evidence Conflict" in (diag.get("safety_note") or ""):
            lines.append("- **Tagged: Evidence Conflict — Human Review Required**")
        lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT} — {len(repo.list_reviews())} reviews, {corrected} corrected")


if __name__ == "__main__":
    main()