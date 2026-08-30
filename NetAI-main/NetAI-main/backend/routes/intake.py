"""Chat-style evidence intake.

One question at a time; every answer is validated by input_validation BEFORE
it moves the conversation forward, and the Python rules / AI are never called
with garbage. Each message is persisted to the 'messages' table.

The chat NEVER answers troubleshooting questions directly — that would bypass
the Accept/Edit/Reject gate. Off-flow input gets a redirect reply.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from db import repo
from input_validation import is_off_flow, validate_field
from routes.auth import require_user

router = APIRouter(prefix="/api/intake", tags=["intake"])

QUESTIONS = {
    "symptom": "What's the symptom? What isn't working?",
    "topology_note": "What's the relevant topology? (which devices, VLANs, subnets)",
    "show_outputs": "Paste the actual show-command output you're seeing.",
}
ORDER = ["symptom", "topology_note", "show_outputs"]

GARBAGE_HINT = {
    "symptom": "That doesn't look like a symptom description yet — try describing what's not working (e.g. \"PC can't reach the server\").",
    "topology_note": "That doesn't look like a topology description yet — name the devices, VLANs, and subnets involved.",
    "show_outputs": "That doesn't look like real show output — paste what the device actually prints (e.g. \"R1# show ip route\").",
}

GUARD = ("I can't diagnose from that directly — once you've given symptom, "
         "topology, and show output, I'll run the full analysis for you to review.")


class ContentIn(BaseModel):
    content: str


def _current_step(case_id: str) -> tuple[int, list[dict]]:
    msgs = repo.list_messages(case_id)
    return sum(1 for m in msgs if m["role"] == "user"), msgs


def _msg_uid(case: dict) -> str:
    """Real mode must use the case owner (auth FK); local stores a sentinel."""
    return case.get("user_id") or repo.LOCAL_UUID


def _ask(msgs: list[dict], case: dict) -> dict:
    step, _ = _current_step(case["id"])
    if step < len(ORDER):
        q = repo.insert_message(case["id"], _msg_uid(case), "assistant", QUESTIONS[ORDER[step]])
        return msgs + [q]
    return msgs


@router.post("/start")
def start_intake(user: dict = Depends(require_user)):
    uid = user["id"]
    case = repo.create_case(uid, "New case (chat intake)", "", None, None, "medium", status="draft")
    q = repo.insert_message(case["id"], uid, "assistant", QUESTIONS["symptom"])
    return {"case_id": case["id"], "messages": [q]}


@router.get("/{case_id}/messages")
def get_messages(case_id: str, user: dict = Depends(require_user)):
    if not repo.get_case(case_id, user_id=user["id"]):
        raise HTTPException(status_code=404, detail="Case not found")
    return {"case_id": case_id, "done": _current_step(case_id)[0] >= len(ORDER), "messages": repo.list_messages(case_id)}


@router.post("/{case_id}/messages")
def send_message(case_id: str, body: ContentIn, user: dict = Depends(require_user)):
    case = repo.get_case(case_id, user_id=user["id"])
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    step, msgs = _current_step(case_id)
    if step >= len(ORDER):
        return {"case_id": case_id, "done": True, "messages": msgs}

    field = ORDER[step]
    content = body.content.strip()
    if not content:
        return {"case_id": case_id, "done": False,
                "messages": msgs + [repo.insert_message(case_id, _msg_uid(case), "assistant",
                                                        "Empty message — " + QUESTIONS[field])]}

    # Step 3: never let the chat become a chatbot. Direct questions and
    # "fix it for me" redirect back to evidence collection.
    if is_off_flow(content):
        msgs.append(repo.insert_message(case_id, _msg_uid(case), "assistant",
                                        GUARD + " " + QUESTIONS[field]))
        return {"case_id": case_id, "done": False, "messages": msgs}

    # Step 1: hard validation gates the field before it's accepted.
    verdict = validate_field(field, content)
    if verdict["errors"]:
        msgs.append(repo.insert_message(case_id, _msg_uid(case), "assistant",
                                        GARBAGE_HINT[field] + " " + verdict["errors"][0]))
        return {"case_id": case_id, "done": False, "messages": msgs}

    # Accepted: persist the answer, echo, and advance.
    user_msg = repo.insert_message(case_id, _msg_uid(case), "user", content)
    msgs.append(user_msg)
    repo.update_case(case_id, {field: content})
    if verdict["warnings"]:
        msgs.append(repo.insert_message(case_id, _msg_uid(case), "assistant", verdict["warnings"][0]))

    if step + 1 < len(ORDER):
        return {"case_id": case_id, "done": False,
                "messages": _ask(msgs, case)}
    else:
        title = " ".join((case.get("symptom") or "").split())[:60] or case["title"]
        repo.update_case(case_id, {"title": title, "status": "draft"})
        msgs.append(repo.insert_message(case_id, _msg_uid(case), "assistant",
                                        "Got it — running Python rules and AI diagnosis now."))
        return {"case_id": case_id, "done": True, "messages": msgs}