"""Load cases_1.csv into dataset_cases (as-is, one row per case).

Run directly:  python -m db.dataset
"""
import csv
from pathlib import Path

from db import repo

CSV = Path(__file__).resolve().parent.parent / "data" / "cases_1.csv"


def import_dataset(csv_path: str | Path = CSV) -> int:
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        repo.upsert_dataset_case({
            "case_id": r["case_id"],
            "title": r["title"],
            "symptom": r["symptom"],
            "topology_note": r.get("topology_note"),
            "show_outputs": r.get("show_outputs"),
            "expected_fault": r["expected_fault"],
            "osi_layer": r.get("osi_layer"),
            "concept": r.get("concept"),
            "severity": r.get("severity"),
            "expected_next_command": r.get("expected_next_command"),
            "expected_fix": r.get("expected_fix"),
            "verification": r.get("verification"),
            "tags": r.get("tags"),
        })
    return len(rows)


if __name__ == "__main__":
    n = import_dataset()
    print(f"imported {n} rows; table count = {repo.count_dataset()}")