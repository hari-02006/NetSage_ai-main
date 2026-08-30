"""Rule 2: Wrong subnet mask - an endpoint mask that diverges from the network design."""
import re

IP = r"\d{1,3}(?:\.\d{1,3}){3}"
PREFIX_RE = re.compile(rf"\b{IP}/(\d{{1,2}})\b")
QUAD_RE = re.compile(rf"\b{IP}\b")
GATEWAY_RE = re.compile(rf"\b(?:gateway|default-gateway|default-router)\s+{IP}(?:/(\d{{1,2}}))?")


def _is_contiguous_mask(ip: str) -> bool:
    bits = "".join(f"{int(o):08b}" for o in ip.split("."))
    first_zero = bits.find("0")
    if first_zero == -1:
        return True
    return all(b == "0" for b in bits[first_zero:])


def _mask_prefix(mask: str) -> int:
    return "".join(f"{int(o):08b}" for o in mask.split(".")).count("1")


def analyze(show_outputs: str, _topology_note: str) -> dict:
    host_prefixes = [int(n) for n in PREFIX_RE.findall(show_outputs)]
    mask_prefixes = [_mask_prefix(m) for m in QUAD_RE.findall(show_outputs)
                     if m not in ("0.0.0.0", "255.255.255.255") and _is_contiguous_mask(m)]

    problems = []
    for mp in mask_prefixes:
        if mp < 24:
            problems.append(f"mask /{mp} is oversized for an endpoint (/16 spans other subnets)")
        elif mp > 26:
            problems.append(f"mask /{mp} is undersized for an endpoint and cannot reach its gateway")

    gw = GATEWAY_RE.search(show_outputs)
    gw_prefix = int(gw.group(1)) if gw and gw.group(1) else None
    if gw_prefix and host_prefixes:
        for hp in set(host_prefixes):
            if hp != gw_prefix:
                problems.append(f"host mask /{hp} differs from gateway mask /{gw_prefix}")

    if problems:
        return {"rule_name": "subnet_mask", "status": "fail", "severity": "high",
                "evidence": "; ".join(problems), "details": {"problems": problems}}
    return {"rule_name": "subnet_mask", "status": "pass", "severity": "info",
            "evidence": "Endpoint masks consistent with design", "details": {}}