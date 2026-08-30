"""Repository layer. Routes use these functions only.

Backing store: Supabase when REAL_SUPABASE, else the local SQLite mirror
(backend/data/netsage.db). /backend/model never calls this module.
"""
import time

from postgrest.exceptions import APIError

from config import REAL_SUPABASE
from db import local_store as local
from db.supabase_client import sb
from uuid import UUID

LOCAL_USER = "local-dev-user"
LOCAL_UUID = "00000000-0000-0000-0000-000000000001"


def _retry_clock_skew(q):
    """PGRST303 "JWT issued at future" is a transient Supabase token-mint
    clock skew; the built query usually succeeds on one immediate retry.
    # ponytail: single retry; if it ever recurs beyond a tick, add backoff or
    # switch list/get_case to the anon-key + user-JWT path."""
    try:
        return q.execute()
    except APIError as e:
        if "PGRST303" not in str(e):
            raise
        time.sleep(1.0)
        return q.execute()


# ---------- local-mode users (Supabase auth lives in auth.users) ----------
def local_user_by_email(email: str) -> dict | None:
    return local.fetch_one("users", {"email": email})


def local_upsert_user(email: str, name: str, password_hash: str) -> dict:
    existing = local_user_by_email(email)
    if existing:
        return existing
    row = {"id": local.gen_id(), "email": email, "name": name, "password_hash": password_hash}
    return local.insert("users", row)


# ---------- cases ----------
def create_case(user_id: str, title: str, symptom: str, topology_note: str | None,
                show_outputs: str | None, severity: str = "medium", status: str = "draft") -> dict:
    if REAL_SUPABASE:
        row = {"user_id": user_id, "title": title, "symptom": symptom,
               "topology_note": topology_note, "show_outputs": show_outputs,
               "severity": severity, "status": status}
        return dict(sb.table("cases").insert(row).execute().data[0])
    row = {"id": local.gen_id(), "user_id": user_id, "title": title, "symptom": symptom,
           "topology_note": topology_note, "show_outputs": show_outputs,
           "severity": severity, "status": status}
    return local.insert("cases", row)


def list_cases(user_id: str | None = None) -> list[dict]:
    if REAL_SUPABASE:
        q = sb.table("cases").select("*")
        if user_id:
            q = q.eq("user_id", user_id)
        data = _retry_clock_skew(q.order("created_at", desc=True)).data
        return [dict(r) for r in data]
    where = {"user_id": user_id} if user_id else None
    return local.fetch_all("cases", where=where, order="rowid desc")


def get_case(case_id: str, user_id: str | None = None) -> dict | None:
    try:
        UUID(case_id)
    except (ValueError, AttributeError):
        return None
    if REAL_SUPABASE:
        q = sb.table("cases").select("*").eq("id", case_id)
        if user_id:
            q = q.eq("user_id", user_id)
        data = _retry_clock_skew(q).data
        return dict(data[0]) if data else None
    where = {"id": case_id}
    if user_id:
        where["user_id"] = user_id
    return local.fetch_one("cases", where)


def update_case_status(case_id: str, status: str) -> None:
    if REAL_SUPABASE:
        sb.table("cases").update({"status": status}).eq("id", case_id).execute()
    else:
        local.update("cases", case_id, {"status": status})


def update_case(case_id: str, changes: dict) -> None:
    if REAL_SUPABASE:
        sb.table("cases").update(changes).eq("id", case_id).execute()
    else:
        local.update("cases", case_id, changes)


# ---------- messages (chat intake transcript) ----------
def insert_message(case_id: str, user_id: str, role: str, content: str) -> dict:
    row = {"case_id": case_id, "user_id": user_id, "role": role, "content": content}
    if REAL_SUPABASE:
        return dict(sb.table("messages").insert(row).execute().data[0])
    row["id"] = local.gen_id()
    return local.insert("messages", row)


def list_messages(case_id: str) -> list[dict]:
    if REAL_SUPABASE:
        data = sb.table("messages").select("*").eq("case_id", case_id).order("created_at").execute().data
        return [dict(r) for r in data]
    return local.fetch_all("messages", {"case_id": case_id}, order="rowid asc")


# ---------- diagnoses ----------
def insert_diagnosis(case_id: str, payload: dict) -> dict:
    if REAL_SUPABASE:
        data = sb.table("diagnoses").insert(payload).execute().data
        return dict(data[0])
    payload["id"] = local.gen_id()
    return local.insert("diagnoses", payload)


def list_diagnoses(case_id: str | None = None) -> list[dict]:
    if REAL_SUPABASE:
        q = sb.table("diagnoses").select("*")
        data = q.order("created_at", desc=True).execute().data
        if case_id:
            data = [d for d in data if d["case_id"] == case_id]
        return [dict(r) for r in data]
    if case_id:
        return local.fetch_all("diagnoses", {"case_id": case_id}, order="rowid desc")
    return local.fetch_all("diagnoses", order="rowid desc")


def latest_diagnosis(case_id: str) -> dict | None:
    """Most recent diagnosis for a case (None if never diagnosed)."""
    topos = list_diagnoses(case_id)
    return topos[0] if topos else None


# ---------- rule_results ----------
def insert_rule_results(case_id: str, results: list[dict]) -> None:
    rows = []
    for r in results:
        row = {
            "case_id": case_id, "rule_name": r["rule_name"], "status": r["status"],
            "severity": r.get("severity"), "evidence": r.get("evidence"),
            "details": r.get("details"),
        }
        if REAL_SUPABASE:
            rows.append(row)
        else:
            row["id"] = local.gen_id()
            rows.append(row)
    if rows:
        insert_rule_result_batch(rows)


def insert_rule_result_batch(rows: list[dict]) -> None:
    if REAL_SUPABASE:
        sb.table("rule_results").insert(rows).execute()
    else:
        local.insert_many("rule_results", rows)


def list_rule_results(case_id: str | None = None) -> list[dict]:
    if REAL_SUPABASE:
        data = sb.table("rule_results").select("*").execute().data
        return [dict(r) for r in data if not case_id or r["case_id"] == case_id]
    if case_id:
        return local.fetch_all("rule_results", {"case_id": case_id}, order="rowid asc")
    return local.fetch_all("rule_results", order="rowid asc")


# ---------- reviews ----------
def insert_review(reviewer_id: str, diagnosis_id: str, decision: str,
                  edited_root_cause: str | None, edited_fix_steps: list | None,
                  reviewer_comment: str) -> dict:
    row = {"reviewer_id": reviewer_id, "diagnosis_id": diagnosis_id, "decision": decision,
           "edited_root_cause": edited_root_cause, "edited_fix_steps": edited_fix_steps,
           "reviewer_comment": reviewer_comment}
    if REAL_SUPABASE:
        return dict(sb.table("reviews").insert(row).execute().data[0])
    row["id"] = local.gen_id()
    return local.insert("reviews", row)


def list_reviews() -> list[dict]:
    if REAL_SUPABASE:
        return [dict(r) for r in sb.table("reviews").select("*").order("created_at", desc=True).execute().data]
    return local.fetch_all("reviews", order="rowid desc")


# ---------- verification ----------
def insert_verification(case_id: str, reviewer_id: str, verification_command: str,
                        result: str, success: bool, notes: str | None = None) -> dict:
    row = {"case_id": case_id, "reviewer_id": reviewer_id,
           "verification_command": verification_command, "result": result,
           "success": success, "notes": notes}
    if REAL_SUPABASE:
        return dict(sb.table("verification_results").insert(row).execute().data[0])
    row["id"] = local.gen_id()
    return local.insert("verification_results", row)


def list_verifications(case_id: str | None = None) -> list[dict]:
    if REAL_SUPABASE:
        data = sb.table("verification_results").select("*").execute().data
        return [dict(r) for r in data if not case_id or r["case_id"] == case_id]
    if case_id:
        return local.fetch_all("verification_results", {"case_id": case_id}, order="rowid asc")
    return local.fetch_all("verification_results", order="rowid asc")


# ---------- dataset_cases ----------
def upsert_dataset_case(row: dict) -> None:
    if REAL_SUPABASE:
        sb.table("dataset_cases").upsert(row, on_conflict="case_id").execute()
    else:
        existing = local.fetch_one("dataset_cases", {"case_id": row["case_id"]})
        if existing:
            local.update("dataset_cases", existing["id"], {k: v for k, v in row.items() if k != "id"})
        else:
            row["id"] = local.gen_id()
            local.insert("dataset_cases", row)


def count_dataset() -> int:
    if REAL_SUPABASE:
        return _retry_clock_skew(sb.table("dataset_cases").select("id", count="exact")).count or 0
    return local.count("dataset_cases")


def find_similar_dataset(concept: str, limit: int = 2) -> list[dict]:
    if REAL_SUPABASE:
        data = _retry_clock_skew(sb.table("dataset_cases").select("*").ilike("concept", concept).limit(limit)).data
        return [dict(r) for r in data]
    return local.fetch_all("dataset_cases", {"concept": concept}, order="rowid asc")[:limit]


def list_dataset(limit: int = 12) -> list[dict]:
    """Read-only reference library (shared, owned by nobody)."""
    if REAL_SUPABASE:
        data = _retry_clock_skew(sb.table("dataset_cases").select("*").limit(limit)).data
        return [dict(r) for r in data]
    return local.fetch_all("dataset_cases", order="rowid asc")[:limit]