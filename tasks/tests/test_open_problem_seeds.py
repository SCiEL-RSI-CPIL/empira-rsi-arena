"""Seed executions of the instance-level open-problem packages: coverage, code identity and record sanity."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAPER = "open-problems-2026-11"


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def digest(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


class OpenProblemSeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = load("validation/open-problems-seed-report.json")
        cls.rows = {row["id"]: row for row in cls.report["tasks"]}
        cls.packages = {record["id"]: record for record in load("catalog/tasks.json") if PAPER in record["paper_ids"]}

    def test_report_has_one_row_for_every_open_problem_package(self):
        self.assertEqual(self.report["mode"], "open_problems_validation")
        self.assertEqual(len(self.report["tasks"]), len(self.rows))
        self.assertEqual(set(self.rows), set(self.packages))
        self.assertEqual(len(self.rows), 1296)
        counted = Counter(row["status"] for row in self.rows.values())
        for status in ("ok", "seed_invalid", "not_run"):
            self.assertEqual(self.report["summary"][status], counted[status])
        self.assertGreaterEqual(counted["ok"], 1060)

    def test_executed_rows_name_the_files_that_are_in_the_library(self):
        for row in self.rows.values():
            suite = self.packages[row["id"]]["execution"]["suite"]
            self.assertEqual((row["protocol"], row["family"]), (suite["protocol"], suite["family"]))
            if row["status"] != "ok":
                self.assertTrue(row["score"] is None and row["reason"], row["id"])
                continue
            self.assertTrue(row["valid"] is True and row["source_execution"] is True and row["fixture_only"] is False)
            self.assertEqual(row["score"], row["result"]["score"])
            self.assertEqual(row["candidate_sha256"], row["file_sha256"][f"suite/{row['id']}/initial_program.py"])
            self.assertEqual(row["evaluator_sha256"], row["file_sha256"][f"suite/{row['id']}/evaluator.py"])
            for name, recorded in row["file_sha256"].items():
                self.assertEqual(digest(name), recorded, f"{row['id']}: {name}")

    def test_no_seed_reaches_the_record_it_is_compared_with(self):
        """A starting program that matched or beat a best-known value would point to a wrong record or verifier."""
        compared = 0
        for row in self.rows.values():
            if row["status"] != "ok":
                continue
            problem = load(f"suite/{row['id']}/problem.json")
            best = problem["parameters"]["best_known"]
            self.assertEqual(row["result"]["best_known"], best, row["id"])
            if best is None:
                self.assertIsNone(row["result"]["beats_best_known"], row["id"])
                continue
            compared += 1
            self.assertFalse(row["result"]["beats_best_known"], row["id"])
            worse = row["score"] > best if problem["direction"] == "minimize" else row["score"] < best
            self.assertTrue(worse, f"{row['id']}: seed {row['score']} against record {best}")
        self.assertGreaterEqual(compared, 1060)

    def test_max_cut_seeds_ran_on_the_replayed_instance_files_and_stay_below_the_record(self):
        """The G-set records are cuts of published solutions on one instance file; the seeds ran on the same file."""
        records = load("validation/gset-record-checks.json")["records"]
        rows = [row for row in self.rows.values() if row["family"] == "maxcut"]
        self.assertEqual({row["id"] for row in rows}, set(records))
        self.assertEqual(len(rows), 71)
        for row in rows:
            record = records[row["id"]]
            self.assertEqual((row["status"], row["valid"], row["protocol"]), ("ok", True, "recreated_verified"), row["id"])
            self.assertEqual(row["prepared_data_sha256"],
                             {f"data/arnew/gset/{record['instance']}": record["instance_sha256"]}, row["id"])
            self.assertEqual(row["result"]["best_known"], record["best_known"], row["id"])
            self.assertIs(row["result"]["beats_best_known"], False, row["id"])
            self.assertLess(row["score"], record["best_known"], row["id"])

    def test_wall_clock_seeds_are_flagged(self):
        for row in self.rows.values():
            if row["status"] != "ok":
                continue
            source = (ROOT / "suite" / row["id"] / "initial_program.py").read_text(encoding="utf-8")
            timed = "time.time(" in source or "perf_counter(" in source
            self.assertEqual(bool(row.get("seed_uses_wall_clock")), timed, row["id"])

    def test_miplib_rows_state_the_objective_sense_of_the_pinned_instance(self):
        rows = [row for row in self.rows.values() if row["family"] == "miplib"]
        self.assertEqual(len(rows), 207)
        for row in rows:
            facts = row["instance_facts"]
            self.assertIn(facts["objective_sense"], ("minimize", "maximize"))
            self.assertRegex(facts["instance_sha256"], r"^[0-9a-f]{64}$")
            instance = load(f"suite/{row['id']}/problem.json")["parameters"]["instance"]
            self.assertEqual(facts["instance_file"], instance + ".mps.gz")
            if row["status"] == "ok" and isinstance(row["result"].get("maximise"), bool):
                self.assertEqual(facts["objective_sense"] == "maximize", row["result"]["maximise"], row["id"])


if __name__ == "__main__":
    unittest.main()
