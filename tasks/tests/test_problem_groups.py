"""Every task package belongs to exactly one problem, and the stated counts are those of the file."""
from __future__ import annotations

import collections
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class ProblemGroupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = load("catalog/problem-groups.json")
        cls.catalog = {row["id"]: row for row in load("catalog/tasks.json")}

    def test_problems_partition_the_catalog(self):
        members = [m for p in self.groups["problems"] for m in p["members"]]
        self.assertEqual(len(members), len(set(members)))
        self.assertEqual(set(members), set(self.catalog))
        self.assertTrue(all(p["members"] for p in self.groups["problems"]))
        self.assertEqual(len({p["id"] for p in self.groups["problems"]}), len(self.groups["problems"]))

    def test_counts_are_those_of_the_problems(self):
        problems = self.groups["problems"]
        counts = self.groups["counts"]
        self.assertEqual(counts["tasks"], len(self.catalog))
        self.assertEqual(counts["problems"], len(problems))
        self.assertEqual(counts["by_decision"], dict(collections.Counter(p["decision"] for p in problems)))
        self.assertEqual(counts["by_area"], dict(collections.Counter(p["area"] for p in problems)))

    def test_variants_of_one_problem_share_an_evaluator_family(self):
        for problem in self.groups["problems"]:
            families = {self.catalog[m]["execution"]["suite"]["family"] for m in problem["members"]}
            if problem["decision"] in ("singleton", "separate problem", "instance family"):
                self.assertEqual(len(families), 1, problem["id"])

    def test_instance_families_hold_the_open_problem_packages(self):
        families = [p for p in self.groups["problems"] if p["decision"] == "instance family"]
        self.assertEqual(len(families), 13)
        members = {m for p in families for m in p["members"]}
        open_problems = {t for t, r in self.catalog.items() if "open-problems-2026-11" in r["paper_ids"]}
        self.assertEqual(members, open_problems)


if __name__ == "__main__":
    unittest.main()
