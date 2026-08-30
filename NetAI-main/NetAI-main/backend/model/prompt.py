"""Loads diagnose_prompt.md so the system prompt and 3 worked examples
are used verbatim, straight from the file (never re-typed in code)."""
import re
import json
from pathlib import Path

PROMPT_PATH = Path(__file__).resolve().parent.parent / "data" / "diagnose_prompt.md"

_TEXT = None


def _text() -> str:
    global _TEXT
    if _TEXT is None:
        _TEXT = PROMPT_PATH.read_text(encoding="utf-8")
    return _TEXT


def system_prompt() -> str:
    """The SYSTEM PROMPT section verbatim (between its heading and WORKED EXAMPLES)."""
    text = _text()
    start = text.index("## SYSTEM PROMPT") + len("## SYSTEM PROMPT")
    end = text.index("## WORKED EXAMPLES (few-shot)")
    return text[start:end].strip()


def worked_examples() -> list[tuple[dict, dict]]:
    """(input, output) pairs parsed verbatim from the WORKED EXAMPLES section
    only (the separate "Input format" / "Required output schema" blocks are
    excluded)."""
    text = _text()
    section = text[text.index("## WORKED EXAMPLES (few-shot)"):]
    parsed = [json.loads(b) for b in re.findall(r"```json\n(.*?)```", section, re.S)]
    inputs = [p for p in parsed if "symptom" in p and "topology_note" in p]
    outputs = [p for p in parsed if "root_cause" in p]
    return list(zip(inputs, outputs))