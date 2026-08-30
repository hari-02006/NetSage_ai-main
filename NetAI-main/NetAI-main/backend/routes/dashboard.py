from collections import Counter, defaultdict

from fastapi import APIRouter, Depends, HTTPException

from db import repo
from routes.auth import require_user
from rules import conflict

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/summary")
def summary(user: dict = Depends(require_user)):
    # Everything is scoped to the signed-in user's own cases.
    uid = user["id"]
    cases = repo.list_cases(user_id=uid)
    case_ids = {c["id"] for c in cases}
    diagnoses = [d for d in repo.list_diagnoses() if d["case_id"] in case_ids]
    reviews = [rv for rv in repo.list_reviews() if rv.get("reviewer_id") == uid]
    verifications = [v for v in repo.list_verifications() if v["case_id"] in case_ids]
    rule_results = [r for r in repo.list_rule_results() if r["case_id"] in case_ids]

    counts = Counter(rv.get("decision") for rv in reviews)
    decided = counts["accept"] + counts["edit"] + counts["reject"]
    agreement = round(counts["accept"] / decided, 3) if decided else 0.0

    latest_by_case = {}
    for d in diagnoses:  # repo returns newest-first
        latest_by_case.setdefault(d["case_id"], d)
    rules_by_case = defaultdict(list)
    for r in rule_results:
        rules_by_case[r["case_id"]].append(r)
    conflicts = sum(
        1 for cid, d in latest_by_case.items()
        if conflict.detect(d, rules_by_case.get(cid, []))
    )

    return {
        "total_cases": len(cases),
        "total_diagnoses": len(diagnoses),
        "ai_agreement_rate": agreement,
        "review_counts": {"accepted": counts["accept"], "edited": counts["edit"], "rejected": counts["reject"]},
        "verified_fixes": sum(1 for v in verifications if v.get("success")),
        "conflicts": conflicts,
        "issue_type_distribution": dict(Counter(d.get("concept") or "unknown" for d in diagnoses)),
    }


@router.get("/cases/{case_id}/timeline")
def timeline(case_id: str, user: dict = Depends(require_user)):
    case = repo.get_case(case_id, user_id=user["id"])
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    events = [
        {"ts": case.get("created_at"), "type": "case_created",
         "detail": f"Case '{case['title']}' created (severity {case.get('severity')})"}
    ]
    for d in repo.list_diagnoses(case_id):
        events.append({"ts": d.get("created_at"), "type": "diagnosis",
                       "detail": f"AI diagnosis: {d.get('concept')} "
                                 f"(confidence {d.get('confidence')})"})
    for r in repo.list_rule_results(case_id):
        events.append({"ts": r.get("created_at"), "type": "rule",
                       "detail": f"{r['rule_name']}: {r['status']}"
                                 + (f" ({r.get('evidence')})" if r.get("status") == "fail" else "")})
    for d in repo.list_diagnoses(case_id):
        for rv in repo.list_reviews():
            if rv.get("diagnosis_id") == d.get("id"):
                events.append({"ts": rv.get("created_at"), "type": "review",
                               "detail": f"Review: {rv['decision']} — {rv.get('reviewer_comment') or 'no comment'}"})
    for v in repo.list_verifications(case_id):
        events.append({"ts": v.get("created_at"), "type": "verification",
                       "detail": f"Verify '{v.get('verification_command')}': "
                                 f"{'OK' if v.get('success') else 'FAILED'} — {v.get('result')}"})
    events.sort(key=lambda e: (e.get("ts") or "", e["type"]))
    return events