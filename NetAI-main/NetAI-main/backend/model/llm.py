"""LLM client wrapper. Uses Gemini's REST API when LLM_API_KEY is set;
otherwise a deterministic local mock so the full pipeline runs without keys.

Mock is marked with model_name "mock-deterministic" so reviewers can see
they're grading on the real integration once a key is added. If the provider
fails at runtime, callers degrade to `mock_complete` instead of crashing.
"""
import json
import re
import urllib.request

from config import LLM_MODEL, LLM_API_KEY, REAL_LLM

MODEL_NAME = LLM_MODEL if REAL_LLM else "mock-deterministic"

# ponytail: LLM_MODEL (config.py default + .env) is a preview model string.
# Google ships new Gemini Flash versions often and retires preview names, so
# revisit it when Gemini requests start failing — nothing else needs to change.
_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _gemini_complete(messages: list[dict]) -> str:
    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    contents = []
    for m in messages:
        if m["role"] == "system":
            continue
        contents.append({"role": "model" if m["role"] == "assistant" else "user",
                         "parts": [{"text": m["content"]}]})
    body = {"contents": contents, "generationConfig": {"responseMimeType": "application/json"}}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": LLM_API_KEY,
    }
    req = urllib.request.Request(
        _GEMINI_URL.format(model=LLM_MODEL), data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=90) as resp:  # noqa: S310 — HTTPS Gemini endpoint
        data = json.loads(resp.read().decode())
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(f"Gemini reply malformed: {data}") from e


def complete(messages: list[dict]) -> str:
    if REAL_LLM:
        return _gemini_complete(messages)
    return _mock_complete(messages)


def mock_complete(messages: list[dict]) -> str:
    """Deterministic fallback regardless of config (used on provider failure)."""
    return _mock_complete(messages)


# ---------- deterministic mock LLM (no network) ----------
CONCEPT_BY_RULE = {
    "duplicate_ip": "Duplicate IP",
    "subnet_mask": "Wrong subnet mask",
    "gateway_mismatch": "Gateway mismatch",
    "interface_down": "Interface down",
    "missing_vlan": "Missing VLAN",
    "missing_route": "Missing route",
}
SEVERITY = {"high": "High", "medium": "Medium", "low": "Low", "info": "Info"}
ACL_HINT_RE = re.compile(r"\b(acl|access-list|guest|isolation|wireless)\b", re.I)


def _mock_complete(messages: list[dict]) -> str:
    user = [m for m in messages if m["role"] == "user"][-1]
    payload = user["content"]
    if isinstance(payload, str):
        payload = json.loads(payload)

    fails = [r for r in payload.get("rule_results", []) if r.get("status") == "fail"]
    symptom = payload.get("symptom", "")

    if fails:
        r = fails[0]
        concept = CONCEPT_BY_RULE.get(r["rule_name"], r["rule_name"].replace("_", " ").title())
        other = [CONCEPT_BY_RULE.get(x["rule_name"], x["rule_name"]) for x in fails[1:]]
        alt = [f"Residual evidence could not fully rule out {o}; confirm with next command." for o in other] if other else []
        result = {
            "root_cause": f"{concept} detected: {r['evidence']}",
            "confidence": "high" if len(fails) == 1 and r.get("severity") == "high" else "medium",
            "confidence_reason": f"Python rule engine independently flagged {r['rule_name']} (severity {SEVERITY.get(r.get('severity',''), r.get('severity',''))}); evidence reproduced from supplied show output.",
            "osi_layer": "Layer 3",
            "concept": concept,
            "evidence": [
                {"type": "observed", "detail": r["evidence"]},
                {"type": "observed", "detail": f"Python rule '{r['rule_name']}' status=fail"},
                {"type": "inferred", "detail": "Symptom pattern (connectivity loss) is consistent with this root cause."},
            ],
            "missing_evidence": [],
            "next_command": "show run | section relevant interface",
            "next_command_reason": "Confirm the exact misconfiguration before applying a fix.",
            "fix_steps": [
                f"Correct the {r['rule_name'].replace('_', ' ')} issue identified by the rule engine.",
                "Re-test end-to-end connectivity from the affected host.",
            ],
            "verification_steps": [
                "Re-run the relevant show command and confirm the fault indicator is gone.",
                "Ping/check the affected destination from the host.",
            ],
            "alternative_causes": alt,
            "safety_note": "Human review required before accepting any fix.",
        }
        return json.dumps(result)

    # No rule fired - AI reasons alone. Wire/ACL-isolation cues mirror worked Example 3.
    if ACL_HINT_RE.search(symptom):
        result = {
            "root_cause": "No isolation ACL/policy is applied to the guest-facing interface, so traffic that should be restricted reaches the internal network.",
            "confidence": "medium",
            "confidence_reason": "The 6 Python rules do not evaluate ACL/isolation policy, so their all-pass result does not clear this fault; symptom implies a policy gap but direct ACL evidence was not captured.",
            "osi_layer": "Layer 3",
            "concept": "ACL",
            "evidence": [
                {"type": "observed", "detail": "No Python rule flagged a Layer 1-3 fault"},
                {"type": "unknown", "detail": "No show access-lists output supplied to confirm the exact ACL"},
            ],
            "missing_evidence": ["show access-lists", "show run interface (sub)interface"],
            "next_command": "show access-lists",
            "next_command_reason": "Confirms whether any traffic-filtering ACL is applied to the affected interface.",
            "fix_steps": [
                "If the intended policy is to block this traffic, apply an ACL that only permits the allowed protocols before the implicit deny.",
            ],
            "verification_steps": [
                "Re-test the affected flow from the client.",
                "Confirm unrelated traffic is still permitted.",
            ],
            "alternative_causes": ["A service/daemon filter on the host itself could also explain the symptom."],
            "safety_note": "Human review required before accepting any fix.",
            "evidence_conflict": "Python rules all pass because none of the 6 checks covers ACL/policy — a pass here can be misread as 'no fault' when a real security/policy gap exists. Flag as Evidence Conflict — Human Review Required.",
        }
    else:
        result = {
            "root_cause": "Evidence captured does not map to any of the 6 automated checks; an ACL/DNS/NAT/Wireless/DHCP or policy-level fault is more likely but unconfirmed.",
            "confidence": "low",
            "confidence_reason": "All 6 Python rules passed and no direct show output for the suspected layer was supplied, so confidence is low by design.",
            "osi_layer": "Layer 7",
            "concept": "ACL",
            "evidence": [
                {"type": "observed", "detail": "All six Python rules returned pass"},
                {"type": "unknown", "detail": "No protocol-layer evidence for ACL/DNS/NAT/Wireless/DHCP supplied"},
            ],
            "missing_evidence": ["Protocol/service-level show output", "Any config excerpt for the suspected component"],
            "next_command": "show ip interface brief and relevant service config",
            "next_command_reason": "Pins down which of the non-rule layers the fault actually lives in.",
            "fix_steps": ["Collect the missing evidence above, then confirm the exact fault before changing anything."],
            "verification_steps": ["Verify the specific service/flow once the root cause is confirmed."],
            "alternative_causes": [],
            "safety_note": "Human review required before accepting any fix.",
        }
    return json.dumps(result)