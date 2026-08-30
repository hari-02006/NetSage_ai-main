"""Pydantic schema validating the LLM's JSON output (diagnose_prompt.md required schema)."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

ObsType = Literal["observed", "inferred", "unknown"]
Confidence = Literal["low", "medium", "high"]


class EvidenceItem(BaseModel):
    type: ObsType
    detail: str


class Diagnosis(BaseModel):
    root_cause: str
    confidence: Confidence
    confidence_reason: str
    osi_layer: str
    concept: str
    evidence: list[EvidenceItem] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    next_command: str
    next_command_reason: str
    fix_steps: list[str] = Field(default_factory=list)
    verification_steps: list[str] = Field(default_factory=list)
    alternative_causes: list[str] = Field(default_factory=list)
    safety_note: str = "Human review required before accepting any fix."
    evidence_conflict: Optional[str] = None