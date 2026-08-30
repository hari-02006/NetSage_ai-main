"""Rule 1: Duplicate IP - two devices configured with the same IPv4 address."""
import re
from collections import Counter, defaultdict

IP = r"\d{1,3}(?:\.\d{1,3}){3}"
OWNER_RE = re.compile(
    rf"\b(PC(?:(?:-\w+))?|PC\s+\w+|Server|Printer|SW\d+|R\d+|Host|Client)\s+({IP})(?:/\d{{1,2}})?",
    re.I,
)
ARP_CHANGING_RE = re.compile(r"(?:arp|mac).{0,60}chang", re.I)


def analyze(show_outputs: str, _topology_note: str) -> dict:
    owners = defaultdict(set)
    for ip, label in OWNER_RE.findall(show_outputs):
        owners[ip].add(label.lower())

    conflicts = {ip: labs for ip, labs in owners.items() if len(labs) >= 2}
    arp_changing = bool(ARP_CHANGING_RE.search(show_outputs))

    if conflicts or arp_changing:
        if conflicts:
            ip = next(iter(conflicts))
            evidence = f"{ip} assigned to {' and '.join(sorted(conflicts[ip]))}"
        else:
            evidence = "ARP/MAC evidence maps to changing owners"
        return {"rule_name": "duplicate_ip", "status": "fail",
                "severity": "high" if conflicts else "medium",
                "evidence": evidence,
                "details": {"owners_by_ip": {k: sorted(v) for k, v in owners.items()},
                            "arp_changing_mac": arp_changing},
                }

    ips = [m.group() for m in re.finditer(rf"\b{IP}\b", show_outputs)]
    dup = [ip for ip, n in Counter(ips).items()
           if n >= 2 and ip not in ("0.0.0.0", "255.255.255.255", "0.0.0.63")]
    is_acls = "access-list" in show_outputs.lower()
    if dup and not is_acls:
        return {"rule_name": "duplicate_ip", "status": "fail", "severity": "medium",
                "evidence": f"{dup[0]} appears multiple times in addressing evidence",
                "details": {"duplicate_ips": dup, "count_fallback": True}}

    return {"rule_name": "duplicate_ip", "status": "pass", "severity": "info",
            "evidence": "No duplicate address observed", "details": {}}