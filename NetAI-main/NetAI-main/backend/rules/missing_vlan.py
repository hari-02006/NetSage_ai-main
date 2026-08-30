"""Rule 5: Missing VLAN - a configured/assigned VLAN is absent from the VLAN database."""
import re

MISSING_RE = re.compile(r"\b(?:does\s+not\s+list|has\s+no|no)\s+VLAN\s+(\d+)\b", re.I)


def analyze(show_outputs: str, _topology_note: str) -> dict:
    missing = [int(m.group(1)) for m in MISSING_RE.finditer(show_outputs)]
    if missing:
        return {"rule_name": "missing_vlan", "status": "fail", "severity": "high",
                "evidence": f"VLAN{'s' if len(missing) > 1 else ''} "
                            f"{', '.join(str(v) for v in missing)} referenced but absent "
                            "from the VLAN database",
                "details": {"missing_vlans": missing}}
    return {"rule_name": "missing_vlan", "status": "pass", "severity": "info",
            "evidence": "All referenced VLANs present", "details": {}}