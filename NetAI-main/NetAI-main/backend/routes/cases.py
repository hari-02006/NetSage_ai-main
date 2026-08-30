from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from config import LLM_MODEL
from db import repo
from model import diagnose as model_diagnose
from rate_limit import rate_limit
from routes.auth import require_user
from rules import conflict, run_all

router = APIRouter(prefix="/api", tags=["cases"])

CONFLICT_TAG = conflict.CONFLICT_TAG


class CaseIn(BaseModel):
    title: str
    symptom: str
    topology_note: str | None = None
    show_outputs: str | None = None
    severity: str = "medium"


class ReviewIn(BaseModel):
    decision: str  # accept | edit | reject
    reviewer_comment: str | None = None
    edited_root_cause: str | None = None
    edited_fix_steps: list[str] | None = None


class VerifyIn(BaseModel):
    verification_command: str
    result: str
    success: bool
    notes: str | None = None


@router.get("/reference")
def reference(limit: int = 8):
    """Shared read-only dataset library (not owned by any user)."""
    return repo.list_dataset(limit=limit)


@router.post("/cases")
def create_case(body: CaseIn, user: dict = Depends(require_user)):
    case = repo.create_case(user["id"], body.title, body.symptom,
                            body.topology_note, body.show_outputs, body.severity)
    return case


@router.get("/cases")
def list_cases(user: dict = Depends(require_user)):
    cases = repo.list_cases(user_id=user["id"])
    for c in cases:
        c["evidence_state"] = dominant_evidence_state(repo.latest_diagnosis(c["id"]))
    return cases


_WEIGHTS = {"observed": 3, "inferred": 2, "unknown": 1}


def dominant_evidence_state(diagnosis: dict | None) -> str:
    """Most representative evidence type of a diagnosis ('observed'/'inferred'/'unknown')."""
    if not diagnosis:
        return "unknown"
    counts = {"observed": 0, "inferred": 0, "unknown": 0}
    for item in diagnosis.get("evidence") or []:
        t = item.get("type") if isinstance(item, dict) else None
        if t in counts:
            counts[t] += 1
    if not any(counts.values()):
        return "unknown"
    return max(counts, key=lambda t: (counts[t], _WEIGHTS[t]))


@router.get("/cases/{case_id}")
def get_case(case_id: str, user: dict = Depends(require_user)):
    case = repo.get_case(case_id, user_id=user["id"])
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    diagnoses = repo.list_diagnoses(case_id)
    case["diagnoses"] = diagnoses
    case["rule_results"] = repo.list_rule_results(case_id)
    case["reviews"] = _reviews_for(case_id, diagnoses)
    case["verifications"] = repo.list_verifications(case_id)
    return case


def _reviews_for(case_id: str, diagnoses: list[dict]) -> list[dict]:
    reviews = []
    for d in diagnoses:
        for rv in repo.list_reviews():
            if rv.get("diagnosis_id") == d.get("id"):
                rv["diagnosis_id"] = d["id"]
                rv["root_cause"] = d.get("root_cause")
                rv["concept"] = d.get("concept")
                reviews.append(rv)
    return reviews


@router.post("/cases/{case_id}/diagnose")
def diagnose(case_id: str, user: dict = Depends(require_user)):
    rate_limit("diagnose", user["id"])  # LLM-spending endpoint — per-user cap
    case = repo.get_case(case_id, user_id=user["id"])
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Intake gate: never spend an AI call on a case with no evidence at all.
    if not "".join([case.get("symptom") or "", case.get("topology_note") or "",
                    case.get("show_outputs") or ""]).strip():
        raise HTTPException(status_code=422, detail="Case has no evidence — collect symptom, topology, and show output first.")

    rule_results = run_all(case["show_outputs"], case["topology_note"])
    similar = _similar(case.get("topology_note") or "", case.get("symptom") or "")

    ai = model_diagnose.diagnose(
        symptom=case["symptom"],
        topology_note=case.get("topology_note"),
        show_outputs=case.get("show_outputs"),
        rule_results=rule_results,
        similar_cases=similar,
    )

    flagged = conflict.detect(ai, rule_results)
    if flagged:
        note = (ai.get("safety_note") or "").strip()
        ai["safety_note"] = (note + "\n" + CONFLICT_TAG).strip()

    repo.insert_rule_results(case_id, rule_results)
    diag_payload = {
        "case_id": case_id,
        "model_name": ai.pop("model_name"),
        "root_cause": ai["root_cause"],
        "confidence": ai["confidence"],
        "confidence_reason": ai["confidence_reason"],
        "osi_layer": ai["osi_layer"],
        "concept": ai["concept"],
        "evidence": ai["evidence"],
        "missing_evidence": ai["missing_evidence"],
        "next_command": ai["next_command"],
        "next_command_reason": ai["next_command_reason"],
        "fix_steps": ai["fix_steps"],
        "verification_steps": ai["verification_steps"],
        "alternative_causes": ai["alternative_causes"],
        "safety_note": ai["safety_note"],
        "raw_response": ai,
    }
    saved = repo.insert_diagnosis(case_id, diag_payload)
    if case["status"] in ("draft", None):
        repo.update_case_status(case_id, "diagnosed" if not flagged else "conflict")

    return {
        "case_id": case_id,
        "diagnosis": saved,
        "rule_results": rule_results,
        "similar_cases": similar,
        "conflict": flagged,
    }


def _similar(topology_note: str, symptom: str) -> list[dict]:
    # Prefer exact concept matches from the dataset; fall back on keyword guesses.
    text = f"{topology_note} {symptom}".lower()
    concepts = ["Duplicate IP", "Wrong subnet mask", "Gateway mismatch", "Interface down",
                "Missing VLAN", "Missing route", "ACL", "DNS", "NAT", "Wireless", "DHCP"]
    for c in concepts:
        if _concept_present(c, text):
            rows = repo.find_similar_dataset(c, 2)
            if rows:
                return rows
    return repo.find_similar_dataset("Missing route", 1)


def _concept_present(concept: str, text: str) -> bool:
    for word in concept.split():
        if word.lower() in {"ip", "down", "route", "mask", "vlan", "gateway", "acl", "dns", "nat", "dhcp"}:
            if word.lower() in text:
                return True
    return False


@router.post("/diagnoses/{diagnosis_id}/review")
def review(diagnosis_id: str, body: ReviewIn, user: dict = Depends(require_user)):
    decision = body.decision.lower()
    if decision not in ("accept", "edit", "reject"):
        raise HTTPException(status_code=422, detail="decision must be accept|edit|reject")
    if decision in ("edit", "reject") and (not body.reviewer_comment or not body.reviewer_comment.strip()):
        raise HTTPException(status_code=422, detail="Edit and Reject require a written reviewer comment")

    diagnosis = next((d for d in repo.list_diagnoses() if d.get("id") == diagnosis_id), None)
    if not diagnosis:
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    edited_fix = body.edited_fix_steps or (diagnosis.get("fix_steps") if decision == "accept" else None)
    edited_root = body.edited_root_cause or (diagnosis.get("root_cause") if decision == "accept" else None)
    if decision == "edit" and not body.edited_root_cause:
        edited_root = diagnosis.get("root_cause")

    saved = repo.insert_review(
        reviewer_id=user["id"],
        diagnosis_id=diagnosis_id,
        decision=decision,
        edited_root_cause=edited_root,
        edited_fix_steps=edited_fix,
        reviewer_comment=body.reviewer_comment or "",
    )
    case_id = diagnosis["case_id"]
    repo.update_case_status(case_id, "reviewed")
    return {**saved, "case_id": case_id}


@router.post("/cases/{case_id}/verify")
def verify(case_id: str, body: VerifyIn, user: dict = Depends(require_user)):
    if not repo.get_case(case_id, user_id=user["id"]):
        raise HTTPException(status_code=404, detail="Case not found")
    saved = repo.insert_verification(case_id, user["id"], body.verification_command,
                                     body.result, body.success, body.notes)
    if body.success:
        repo.update_case_status(case_id, "verified")
    return saved