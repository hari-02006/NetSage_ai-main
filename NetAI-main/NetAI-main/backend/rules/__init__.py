"""Rule registry: runs all 6 deterministic checks over a case's evidence.

Each rule takes (show_outputs, topology_note) and returns
{rule_name, status, severity, evidence, details}.
"""
from rules import duplicate_ip, gateway_mismatch, interface_down, missing_route, missing_vlan, subnet_mask

RULES = [
    duplicate_ip.analyze,
    subnet_mask.analyze,
    gateway_mismatch.analyze,
    interface_down.analyze,
    missing_vlan.analyze,
    missing_route.analyze,
]


def run_all(show_outputs: str, topology_note: str | None = None) -> list[dict]:
    return [fn(show_outputs or "", topology_note or "") for fn in RULES]