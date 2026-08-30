"""Case-aware assistant endpoint: Ask NetSage on a case page."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from db import repo
from model import assistant
from rate_limit import rate_limit
from routes.auth import require_user

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


class AskIn(BaseModel):
    question: str


@router.post("/{case_id}/ask")
def ask(case_id: str, body: AskIn, user: dict = Depends(require_user)):
    rate_limit("assistant", user["id"])  # real LLM path spends tokens too
    case = repo.get_case(case_id, user_id=user["id"])
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    question = (body.question or "").strip()[:500]
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be empty")
    return {
        "answer": assistant.answer(
            question,
            case,
            repo.list_rule_results(case_id),
            repo.latest_diagnosis(case_id),
        )
    }