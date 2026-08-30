"""Diagnosis orchestration for /backend/model.

Builds the documented input object, sends system prompt + 3 worked examples
+ the case as chat turns, then validates the LLM's JSON against schema.py,
retrying once on invalid JSON. Never touches the DB.
"""
import json
import re

from model import llm, prompt
from model.schema import Diagnosis

def build_input(symptom: str, topology_note: str, show_outputs: str,
                rule_results: list[dict], similar_cases: list[dict]) -> dict:
    return {
        "symptom": symptom,
        "topology_note": topology_note or "",
        "show_outputs": show_outputs or "",
        "rule_results": [
            {k: r.get(k) for k in ("rule_name", "status", "severity", "evidence")}
            for r in rule_results
        ],
        "similar_cases": [
            {k: c.get(k) for k in ("case_id", "expected_fault", "concept")}
            for c in similar_cases
        ],
    }


def diagnose(symptom: str, topology_note: str, show_outputs: str,
             rule_results: list[dict], similar_cases: list[dict]) -> dict:
    """Return validated diagnosis dict (schema fields + model_name)."""
    input_obj = build_input(symptom, topology_note, show_outputs, rule_results, similar_cases)

    messages = [{"role": "system", "content": prompt.system_prompt()}]
    for ex_input, ex_output in prompt.worked_examples():
        messages.append({"role": "user", "content": json.dumps(ex_input)})
        messages.append({"role": "assistant", "content": json.dumps(ex_output)})
    messages.append({"role": "user", "content": json.dumps(input_obj)})

    last_error = None
    for attempt in (1, 2):
        try:
            text = llm.complete(messages)
            data = _parse_json(text)
            validated = Diagnosis(**data)
            result = validated.model_dump()
            result["model_name"] = llm.MODEL_NAME
            return result
        except (json.JSONDecodeError, ValueError, TypeError) as e:
            last_error = str(e)
            messages.append({"role": "user",
                             "content": f"Your previous reply was not valid JSON matching the schema. "
                                        f"Error: {last_error}. Reply with ONLY the JSON object."})
        except Exception as e:  # network / provider failure — degrade to the deterministic mock
            data = _parse_json(llm.mock_complete(messages))
            result = Diagnosis(**data).model_dump()
            result["model_name"] = "mock-deterministic"
            return result

    raise RuntimeError(f"LLM returned invalid JSON on both attempts: {last_error}")


def _parse_json(text: str) -> dict:
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced.group(1).strip()
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("LLM reply was not a JSON object")
    return data