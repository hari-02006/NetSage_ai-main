"""Phase 6 — Evidence Conflict detection.

Compares the AI's leading concept/root-cause against failing rule_results.
If a rule failed but the AI's concept doesn't line up with it, the diagnosis
is tagged "Evidence Conflict — Human Review Required". Also respects the AI's
own self-flagged evidence_conflict note (diagnose_prompt.md worked Example 3).
"""
RULE_CONCEPT_HINTS = {
    "duplicate_ip": ["duplicate ip", "ip conflict", "same ip", "duplicate address"],
    "subnet_mask": ["subnet mask", "mask"],
    "gateway_mismatch": ["gateway"],
    "interface_down": ["interface down", "interface is down", "down interface"],
    "missing_vlan": ["vlan"],
    "missing_route": ["missing route", "route", "routing"],
}

CONFLICT_TAG = "Evidence Conflict — Human Review Required"


def detect(diagnosis: dict, rule_results: list[dict]) -> dict | None:
    """Returns {flagged: True, message} when in conflict, else None."""
    if diagnosis.get("evidence_conflict") or CONFLICT_TAG in (diagnosis.get("safety_note") or ""):
        return {"flagged": True, "message": CONFLICT_TAG}
    fails = [r for r in rule_results if r.get("status") == "fail"]
    if not fails:
        return None

    concept = (diagnosis.get("concept") or "").lower()
    for r in fails:
        hints = RULE_CONCEPT_HINTS.get(r.get("rule_name", ""), [])
        if not any(h in concept for h in hints):
            return {
                "flagged": True,
                "message": CONFLICT_TAG,
                "rule": r.get("rule_name"),
                "ai_concept": diagnosis.get("concept"),
                "explanation": (f"Python rule '{r.get('rule_name')}' failed "
                                f"({r.get('evidence', '')[:120]}) but the AI's concept "
                                f"'{diagnosis.get('concept')}' does not match that finding."),
            }
    return None