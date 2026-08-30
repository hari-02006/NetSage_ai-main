"""End-to-end API smoke test. Run: python -m tests.e2e_smoke"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app
from db import repo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
DATA = Path(__file__).resolve().parent.parent.parent / "cases_1.csv"
ROWS = {r["case_id"]: r for r in csv.DictReader(open(DATA, encoding="utf-8"))}


def main():
    client = TestClient(app)

    print("== create case NS-026 (missing route) ==")
    src = ROWS["NS-026"]
    r = client.post("/api/cases", json={
        "title": src["title"], "symptom": src["symptom"],
        "topology_note": src["topology_note"], "show_outputs": src["show_outputs"],
        "severity": src["severity"].lower()})
    assert r.status_code == 200, r.text
    case = r.json()
    print("created:", case["id"], case["status"])

    print("== diagnose ==")
    r = client.post(f"/api/cases/{case['id']}/diagnose")
    assert r.status_code == 200, r.text
    diag = r.json()
    assert diag["diagnosis"]["concept"], diag
    fails = [x["rule_name"] for x in diag["rule_results"] if x["status"] == "fail"]
    print("failing rules:", fails, "| AI concept:", diag["diagnosis"]["concept"],
          "| conflict:", diag["conflict"])

    print("== review: reject without comment must 422 ==")
    diag_id = diag["diagnosis"]["id"]
    r = client.post(f"/api/diagnoses/{diag_id}/review", json={"decision": "reject"})
    print("status:", r.status_code)
    assert r.status_code == 422

    print("== review: accept with comment ==")
    r = client.post(f"/api/diagnoses/{diag_id}/review", json={
        "decision": "accept", "reviewer_comment": "Rule + AI agree, sounds right."})
    assert r.status_code == 200, r.text
    print("review:", r.json()["decision"])

    print("== verify ==")
    r = client.post(f"/api/cases/{case['id']}/verify", json={
        "verification_command": "show ip route", "result": "192.168.20.0/24 present",
        "success": True, "notes": "static route added"})
    assert r.status_code == 200, r.text

    print("== list/get ==")
    r = client.get("/api/cases")
    assert r.status_code == 200 and len(r.json()) >= 1
    r = client.get(f"/api/cases/{case['id']}")
    assert r.status_code == 200
    print("case diagnoses:", len(r.json()["diagnoses"]),
          "reviews:", len(r.json()["reviews"]))

    print("== dashboard summary ==")
    r = client.get("/api/dashboard/summary")
    print(r.json())

    print("== timeline ==")
    r = client.get(f"/api/cases/{case['id']}/timeline")
    assert r.status_code == 200
    for e in r.json():
        print(" ", e["ts"], e["type"], "|", e["detail"])
    print("SMOKE OK")


if __name__ == "__main__":
    main()