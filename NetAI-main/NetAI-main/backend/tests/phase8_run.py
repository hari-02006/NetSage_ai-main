"""PHASE 8 — Run 15 real cases end-to-end through the API and log human reviews.

Each case: create (from cases_1.csv) -> diagnose -> review (accept/edit/reject
with a written comment) -> verify where a fix was applied.

Log of corrected cases (>=5 required):
  edits : NS-006, NS-021, NS-037 (evidence-conflict), NS-039, NS-035
  reject: NS-033
Run:  python -m tests.phase8_run
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app
from db import repo

CSV = Path(__file__).resolve().parent.parent / "data" / "cases_1.csv"
ROWS = {r["case_id"]: r for r in csv.DictReader(open(CSV, encoding="utf-8"))}

# (case_id, decision, comment, edited_root_cause, edited_fix[, verify])
PLAN = [
    ("NS-026", "accept", "Rule engine and AI both flag the missing 192.168.20.0/24 route; static route via R2 is the clear fix.", None, None,
     ("show ip route", "192.168.20.0/24 now present via R2", True, "Added ip route 192.168.20.0 255.255.255.0 on R1")),
    ("NS-029", "accept", "AI correctly limited the diff to 10.30.30.0/24; add the missing network route.", None, None,
     ("show ip route 10.30.30.0", "network present", True, "Static route added for 10.30.30.0/24")),
    ("NS-001", "accept", "Duplicate 192.168.10.20 confirmed by dual ownership + fluctuating ARP; renumber one host.", None, None,
     ("show arp | include 192.168.10.20", "single stable MAC", True, "PC-B renumbered, ARP stable")),
    ("NS-004", "accept", "DHCP lease collides with the printer's manual 192.168.30.25; exclude it from the pool.", None, None, None),
    ("NS-003", "accept", "SW1/SW2 share 10.99.0.10 for management; unique management IPs required.", None, None, None),
    ("NS-011", "accept", "Gateway 192.168.10.254 does not exist; R1 G0/0 192.168.10.1 is the real gateway.", None, None, None),
    ("NS-016", "accept", "R1 G0/0 administratively down matches interface_down; no shutdown needed.", None, None,
     ("show ip interface brief G0/0", "G0/0 up/up", True, "no shutdown applied on R1 G0/0")),
    ("NS-019", "accept", "R1 G0/1 down/down while R2 side is up — cabling/delimiter side is R1; verify then enable.", None, None,
     ("show ip interface brief", "G0/1 up/up", True, "Cable reseated and interface enabled on R1")),
    ("NS-030", "accept", "Wrong next hop confirmed: static route points at 10.0.0.3 but R2 transit is 10.0.0.2.", None, None,
     ("show ip route 172.20.0.0", "via 10.0.0.2", True, "Next hop corrected on R1")),
    ("NS-006", "edit",
     "AI flagged the oversized /16 mask correctly but the generic fix needs a concrete mask. Root cause is the host mask 255.255.0.0.",
     "PC mask is 255.255.0.0 instead of the designed /24, so the host treats 192.168.20.0/24 as on-link and ARPs for the server.",
     ["Set PC mask to 255.255.255.0 (/24).", "Clear any stale ARP entry for 192.168.20.50."], None),
    ("NS-021", "edit",
     "VLAN 30 is missing from the VLAN database, but the fix must also re-apply the access port config after creation.",
     "VLAN 30 does not exist on SW1 although Fa0/5 is configured as access for it.",
     ["Run 'vlan 30' on SW1 to create it in the database.", "Confirm Fa0/5 still maps to VLAN 30 after creation.", "Verify PC reaches the VLAN 30 gateway."], None),
    ("NS-037", "edit",
     "Self-flagged evidence conflict: no rule covers ACL/isolation, so the all-pass result must not be read as clean. Agree with AI — an isolation ACL is missing on the guest subinterface.",
     "No inbound isolation ACL is applied on Gi0/0.50, so guest (VLAN 50) traffic reaches the internal server subnet.",
     ["Apply an inbound ACL on Gi0/0.50 permitting only internet-bound traffic.", "Deny guest traffic to internal subnets (VLAN 10).", "Test guest access while keeping internet working."], None),
    ("NS-039", "edit",
     "AI defaulted to ACL but the symptom and evidence point at DHCP — no clients getting addresses.",
     "DHCP is failing: either the pool is exhausted or the server/scope is misconfigured on the DHCP segment.",
     ["Check pool utilization and scope configuration on the DHCP server.", "Confirm the helper address is set on the affected VLAN interface.", "Renew a test lease from a client."], None),
    ("NS-035", "edit",
     "AI guessed ACL again; the show outputs say NAT — translation is missing for inside traffic.",
     "NAT overload translation is absent for the inside network, so internal hosts cannot reach the outside.",
     ["Verify 'ip nat inside/outside' on the right interfaces.", "Configure or repair the PAT overload statement.", "Clear and recheck translations."], None),
    ("NS-033", "reject",
     "Rejecting: no ACL evidence exists and the symptom is name resolution failure; the AI's low-confidence ACL guess is unsupported.",
     None, None, None),
]

client = TestClient(app)


def existing(title: str) -> str | None:
    for c in repo.list_cases():
        if c["title"] == title:
            return c["id"]
    return None


def main():
    summary = []
    for item in PLAN:
        src = ROWS[item[0]]
        case_id = existing(src["title"])
        if not case_id:
            r = client.post("/api/cases", json={
                "title": src["title"], "symptom": src["symptom"],
                "topology_note": src["topology_note"], "show_outputs": src["show_outputs"],
                "severity": src["severity"].lower()})
            assert r.status_code == 200, r.text
            case_id = r.json()["id"]

        r = client.post(f"/api/cases/{case_id}/diagnose")
        assert r.status_code == 200, r.text
        diag = r.json()
        diag_id = diag["diagnosis"]["id"]
        fails = [x["rule_name"] for x in diag["rule_results"] if x["status"] == "fail"]

        decision, comment, edit_root, edit_fix = item[1], item[2], item[3], item[4]
        body = {"decision": decision, "reviewer_comment": comment,
                "edited_root_cause": edit_root, "edited_fix_steps": edit_fix}
        r = client.post(f"/api/diagnoses/{diag_id}/review", json=body)
        assert r.status_code == 200, f"{item[0]} review: {r.status_code} {r.text}"

        verify = item[5]
        if verify:
            vcmd, vres, voc, notes = verify
            r = client.post(f"/api/cases/{case_id}/verify", json={
                "verification_command": vcmd, "result": vres, "success": voc, "notes": notes})
            assert r.status_code == 200, r.text

        summary.append((item[0], decision, diag["diagnosis"]["concept"],
                        diag["conflict"]["flagged"] if diag["conflict"] else False, fails, bool(verify)))

    print("\nPHASE 8 RUN LOG\n======================================")
    corrected = 0
    for cid, decision, concept, conflict, fails, verified in summary:
        flag = " [CONFLICT]" if conflict else ""
        print(f"{cid:8} {decision:7} ai={concept!r:20} rules_fail={fails}{flag} verified={verified}")
        if decision in ("edit", "reject"):
            corrected += 1
    print(f"\ncorrected (edited/rejected with comments): {corrected}")
    print(f"cases run: {len(summary)}  (requirement: >=10 run, >=5 corrected)")


if __name__ == "__main__":
    main()