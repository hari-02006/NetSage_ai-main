"""Demo replay — prints the end-to-end story for two cases from the real logged
pipeline (as recorded by tests/phase8_run):
  1. NS-026 missing-route happy path  (evidence -> rules -> AI -> accept -> verify)
  2. NS-037 AI/Python evidence conflict (rules silent, AI self-flags, human edits)

Run:  python -m tests.demo_replay
"""
from db import repo

CASES = {c["title"]: c for c in repo.list_cases()}
DIAGS = {d["id"]: d for d in repo.list_diagnoses()}
REVIEWS = {rv["diagnosis_id"]: rv for rv in repo.list_reviews()}
RULES = repo.list_rule_results()


def rules_for(case_id):
    return [r for r in RULES if r["case_id"] == case_id]


def replay(title):
    case = CASES[title]
    rules = rules_for(case["id"])
    diag = next(d for d in repo.list_diagnoses(case["id"]) if d)
    rv = REVIEWS.get(diag["id"])
    ver = repo.list_verifications(case["id"])

    print("=" * 72)
    print(f"CASE: {case['title']}")
    print(f"Symptom: {case['symptom']}")
    print(f"Evidence (show outputs):")
    print(f"  {case['show_outputs']}")
    print("\nPython rules:")
    for r in rules:
        mark = "FAIL" if r["status"] == "fail" else "pass"
        print(f"  [{mark:4}] {r['rule_name']}: {r['evidence']}")
    print(f"\nAI diagnosis:")
    print(f"  concept:        {diag.get('concept')}  (confidence {diag.get('confidence')})")
    print(f"  root cause:     {diag.get('root_cause')}")
    print(f"  next command:   {diag.get('next_command')}")
    print(f"  confidence why: {diag.get('confidence_reason')}")
    if "Evidence Conflict" in (diag.get("safety_note") or ""):
        print("  ** TAGGED: Evidence Conflict — Human Review Required **")
    if rv:
        print(f"\nHuman review:   {rv['decision'].upper()}")
        print(f"  comment:      {rv.get('reviewer_comment')}")
        if rv.get("edited_root_cause"):
            print(f"  edited cause: {rv.get('edited_root_cause')}")
    if ver:
        for v in ver:
            print(f"\nVerification:   '{v['verification_command']}' -> {v['result']} [OK]" if v["success"] else "\n(pending)")
    print()


def main():
    replay("Missing route to server network")      # NS-026 happy path
    print("\n\n\n")
    replay("Guest Wi-Fi reaches internal server (isolation failure)")  # NS-037 conflict path


if __name__ == "__main__":
    main()