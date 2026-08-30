"""Rule 3: Gateway mismatch - configured default gateway disagrees with the real router."""
import ipaddress
import re

IP = r"\d{1,3}(?:\.\d{1,3}){3}"
HOST_RE = re.compile(rf"\b(?:PC|host|client|server|printer)\s+{IP}/(\d{{1,2}})", re.I)
GATEWAY_RE = re.compile(rf"\b(?:gateway|default-gateway|default-router)\s+({IP})", re.I)
INTERFACE_RE = re.compile(rf"\b(?:G\d/\d+|Gi\d/\d+|Fa\d+/?\d*|Eth\d+/\d+|\w+?\d(?:\.\d)*)\s+({IP})(?:/\d{{1,2}})?\b")
ROUTER_RE = re.compile(rf"\bR\d+\s+({IP})(?:/\d{{1,2}})?")


def analyze(show_outputs: str, _topology_note: str) -> dict:
    gateways = [m.group(1) for m in GATEWAY_RE.finditer(show_outputs)]
    if not gateways:
        return {"rule_name": "gateway_mismatch", "status": "pass", "severity": "info",
                "evidence": "No gateway configured to compare", "details": {}}

    host = HOST_RE.search(show_outputs)
    host_ip = None
    host_pref = None
    if host:
        host_ip = host.group(0).split("/")[0].split()[-1]
        host_pref = int(host.group(1))

    router_ips = ([m.group(1) for m in INTERFACE_RE.finditer(show_outputs)]
                  + [m.group(1) for m in ROUTER_RE.finditer(show_outputs)])

    problems = []
    for g in gateways:
        if host_ip and host_pref:
            net = ipaddress.ip_network(f"{host_ip}/{host_pref}", strict=False)
            if ipaddress.ip_address(g) not in net:
                problems.append(f"gateway {g} is not inside host subnet {net}")
        for r in router_ips:
            if r != g and host_ip and host_pref and ipaddress.ip_address(r) in ipaddress.ip_network(f"{host_ip}/{host_pref}", strict=False):
                problems.append(f"gateway {g} differs from router gateway {r} on host subnet")
        if len(gateways) > 1 and len(set(gateways)) > 1:
            problems.append(f"conflicting gateway values {set(gateways)}")

    if problems:
        return {"rule_name": "gateway_mismatch", "status": "fail", "severity": "high",
                "evidence": "; ".join(sorted(set(problems))), "details": {"gateways": gateways}}
    return {"rule_name": "gateway_mismatch", "status": "pass", "severity": "info",
            "evidence": "Gateway consistent with router", "details": {}}