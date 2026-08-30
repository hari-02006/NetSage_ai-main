"""Rule 6: Missing route - a needed network has no route, or the route points at the wrong next hop."""
import re

IP = r"\d{1,3}(?:\.\d{1,3}){3}"
NO_NET_RE = re.compile(rf"\bno\s+((?:{IP})(?:/\d{{1,2}})?|0\.0\.0\.0/0)\b", re.I)
NO_ROUTE_TO_RE = re.compile(rf"\bno\s+route\s+to\s+((?:{IP})(?:/\d{{1,2}})?)", re.I)
WRONG_NH_RE = re.compile(rf"\bvia\s+({IP})\b", re.I)
TRANSIT_RE = re.compile(rf"\btransit\s+ip\s+is\s+({IP})", re.I)


def analyze(show_outputs: str, _topology_note: str) -> dict:
    missing = ([m.group(1) for m in NO_NET_RE.finditer(show_outputs)]
               + [m.group(1) for m in NO_ROUTE_TO_RE.finditer(show_outputs)])
    wrong_nh = []
    via = WRONG_NH_RE.findall(show_outputs)
    transit = TRANSIT_RE.findall(show_outputs)
    if via and transit:
        for v in via:
            for t in transit:
                if v != t:
                    wrong_nh.append((v, t))

    if missing:
        return {"rule_name": "missing_route", "status": "fail", "severity": "high",
                "evidence": f"Route to {', '.join(missing)} absent from the routing table",
                "details": {"missing_networks": missing}}
    if wrong_nh:
        detail = "; ".join(f"route next hop {via} but transit is {actual}" for via, actual in wrong_nh)
        return {"rule_name": "missing_route", "status": "fail", "severity": "high",
                "evidence": detail, "details": {"wrong_next_hops": wrong_nh}}
    return {"rule_name": "missing_route", "status": "pass", "severity": "info",
            "evidence": "Routing table covers the needed networks", "details": {}}