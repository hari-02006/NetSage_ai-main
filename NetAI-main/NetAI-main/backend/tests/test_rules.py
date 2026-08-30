"""Unit tests: one per rule, using real rows from cases_1.csv.

Run:  python -m unittest tests.test_rules -v
"""
import csv
import unittest
from pathlib import Path

from rules import run_all

CSV = Path(__file__).resolve().parent.parent / "data" / "cases_1.csv"
ROWS = {r["case_id"]: r for r in csv.DictReader(open(CSV, encoding="utf-8"))}


def run_case(case_id):
    r = ROWS[case_id]
    return run_all(r["show_outputs"], r["topology_note"])


def result(results, rule_name):
    return next(x for x in results if x["rule_name"] == rule_name)


class DuplicateIpTest(unittest.TestCase):
    def test_fail_on_ns001(self):
        self.assertEqual(result(run_case("NS-001"), "duplicate_ip")["status"], "fail")

    def test_pass_on_ns026(self):
        self.assertEqual(result(run_case("NS-026"), "duplicate_ip")["status"], "pass")


class SubnetMaskTest(unittest.TestCase):
    def test_fail_on_ns006(self):
        self.assertEqual(result(run_case("NS-006"), "subnet_mask")["status"], "fail")

    def test_pass_on_ns001(self):
        self.assertEqual(result(run_case("NS-001"), "subnet_mask")["status"], "pass")


class GatewayMismatchTest(unittest.TestCase):
    def test_fail_on_ns011(self):
        self.assertEqual(result(run_case("NS-011"), "gateway_mismatch")["status"], "fail")

    def test_pass_on_ns001(self):
        self.assertEqual(result(run_case("NS-001"), "gateway_mismatch")["status"], "pass")


class InterfaceDownTest(unittest.TestCase):
    def test_fail_on_ns016(self):
        self.assertEqual(result(run_case("NS-016"), "interface_down")["status"], "fail")

    def test_pass_on_ns008(self):
        self.assertEqual(result(run_case("NS-008"), "interface_down")["status"], "pass")


class MissingVlanTest(unittest.TestCase):
    def test_fail_on_ns021(self):
        self.assertEqual(result(run_case("NS-021"), "missing_vlan")["status"], "fail")

    def test_pass_on_ns008(self):
        self.assertEqual(result(run_case("NS-008"), "missing_vlan")["status"], "pass")


class MissingRouteTest(unittest.TestCase):
    def test_fail_on_ns026(self):
        self.assertEqual(result(run_case("NS-026"), "missing_route")["status"], "fail")

    def test_pass_on_ns008(self):
        self.assertEqual(result(run_case("NS-008"), "missing_route")["status"], "pass")


if __name__ == "__main__":
    unittest.main(verbosity=2)