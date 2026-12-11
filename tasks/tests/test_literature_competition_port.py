"""The literature and competition packages added on 2026-12-12: completeness, seed receipts and provenance.

validation/literature-competition-report.json holds one executed seed per package, bound to the code that ran
it; validation/literature-competition-provenance.json says where every added or changed file comes from. The
tests compare both with the files of the library and with the receipts the source library wrote for the same
seeds, and re-run the two seeds that need no prepared data.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "suite/_lib")]
from autoresearch_tasks.registry import get_task  # noqa: E402
from autoresearch_tasks.runner import evaluate_suite  # noqa: E402

COLLECTIONS = {"science-chemistry_literature": 5, "science-physical_chemistry": 4, "science-competitions": 8, "kaggle-competitions": 4}
PACKAGE_FILES = ("task.json", "problem.json", "evaluator.py", "initial_program.py", "config.yaml", "README.txt")
SOURCE_RECEIPTS = {"science-chemlit-": "validation/chemistry-literature-checks.json", "science-physchem-": "validation/physical-chemistry-checks.json",
                   "competition-": "validation/competitions-checks.json", "kaggle-": "validation/kaggle-checks.json"}
# Prediction tasks: held-out values are in the evaluator's process, so the candidate file is never executed there.
SANDBOXED_FAMILIES = ("science_chemlit_", "science_physchem_", "competition_sampl_logp", "competition_m4_forecast", "kaggle_")


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def digest(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def locked_digests():
    """{requirement path: SHA-256} of every prepared file the four data locks pin."""
    found = {}
    for name, key, prefix in (("chemistry_literature", "derived", "data/chemistry_literature/"), ("physical_chemistry", "derived", "data/physical_chemistry/"),
                              ("competitions", "files", "data/competitions/"), ("kaggle", "files", "data/kaggle/")):
        for entry in load(f"catalog/{name}-data-lock.json")[key]:
            found[prefix + entry["path"]] = entry["sha256"]
    return found


class LiteratureCompetitionPortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = load("validation/literature-competition-report.json")
        cls.rows = {row["id"]: row for row in cls.report["tasks"]}
        cls.catalog = {record["id"]: record for record in load("catalog/tasks.json")}
        cls.packages = {task: record for task, record in cls.catalog.items() if set(record["paper_ids"]) & set(COLLECTIONS)}

    def test_every_added_package_is_complete_and_catalogued(self):
        index = {row["id"]: row for row in load("suite/index.json")["tasks"]}
        papers = {paper["id"]: paper for paper in load("catalog/papers.json")}
        self.assertEqual(len(self.packages), 21)
        for collection, count in COLLECTIONS.items():
            members = {task for task, record in self.packages.items() if record["paper_ids"] == [collection]}
            self.assertEqual((len(members), set(papers[collection]["task_ids"])), (count, members))
        for task_id, record in self.packages.items():
            for name in PACKAGE_FILES:
                self.assertTrue((ROOT / "suite" / task_id / name).is_file(), f"{task_id}/{name}")
            problem, suite = load(f"suite/{task_id}/problem.json"), record["execution"]["suite"]
            self.assertEqual((problem["id"], problem["protocol"], problem["family"]), (task_id, suite["protocol"], suite["family"]))
            self.assertEqual((index[task_id]["protocol"], index[task_id]["family"], index[task_id]["direction"]),
                             (suite["protocol"], suite["family"], problem["direction"]))
            self.assertEqual(load(f"suite/{task_id}/task.json"), record)

    def test_report_has_one_executed_seed_for_every_added_package(self):
        self.assertEqual(self.report["mode"], "literature_competition_validation")
        self.assertEqual((len(self.report["tasks"]), set(self.rows)), (21, set(self.packages)))
        self.assertEqual(self.report["summary"], {"ok": 21, "not_run": 0, "identical_to_recorded": 21, "equal_to_1e-9": 0, "differs_from_recorded": 0})
        for row in self.rows.values():
            suite = self.packages[row["id"]]["execution"]["suite"]
            self.assertEqual((row["protocol"], row["family"], row["status"]), (suite["protocol"], suite["family"], "ok"))
            self.assertTrue(row["valid"] is True and row["source_execution"] is True and row["fixture_only"] is False)
            self.assertEqual(row["score"], row["result"]["score"])
            self.assertEqual(row["candidate_sha256"], row["file_sha256"][f"suite/{row['id']}/initial_program.py"])
            self.assertEqual(row["evaluator_sha256"], row["file_sha256"][f"suite/{row['id']}/evaluator.py"])
            for name, recorded in row["file_sha256"].items():
                self.assertEqual(digest(name), recorded, f"{row['id']}: {name}")

    def test_seed_scores_are_the_ones_the_source_library_recorded(self):
        for task_id, row in self.rows.items():
            receipt = next(path for prefix, path in SOURCE_RECEIPTS.items() if task_id.startswith(prefix))
            recorded = load(receipt)["tasks"][task_id]["seed_score"]
            self.assertEqual(row["recorded_in_source"], {"score": recorded, "receipt": receipt}, task_id)
            self.assertEqual((row["score"], row["agreement"]), (recorded, "identical_to_recorded"), task_id)

    def test_seeds_ran_on_the_files_the_data_locks_pin(self):
        locked = locked_digests()
        for task_id, row in self.rows.items():
            required = [item[5:] for item in self.packages[task_id]["execution"]["suite"]["requires"] if item.startswith("file:data/")]
            self.assertEqual(sorted(row["prepared_data_sha256"]), sorted(required), task_id)
            for name, recorded in row["prepared_data_sha256"].items():
                self.assertEqual(recorded, locked[name], f"{task_id}: {name}")
        self.assertEqual(sum(bool(row["prepared_data_sha256"]) for row in self.rows.values()), 19)  # two contest tasks need no data

    def test_prediction_tasks_never_execute_the_candidate_in_the_evaluator(self):
        sandboxed = 0
        for task_id, row in self.rows.items():
            text = (ROOT / "suite" / task_id / "evaluator.py").read_text(encoding="utf-8")
            change = row["evaluator_adaptation"]
            if row["family"].startswith(SANDBOXED_FAMILIES):
                sandboxed += 1
                self.assertIn("sandboxed.run(program_path, task, timeout=TIMEOUT)", text, task_id)
                self.assertNotIn("runtime.run(", text, task_id)
                self.assertTrue(change["change"].startswith("sandboxed.run(program_path, task, timeout=TIMEOUT) in place of runtime.run"), task_id)
                self.assertNotEqual(change["source_evaluator_sha256"], row["evaluator_sha256"], task_id)
            else:  # constructions are returned by the candidate's function and checked in full
                self.assertIn("runtime.run(program_path, task, timeout=TIMEOUT)", text, task_id)
                self.assertTrue(change["change"].startswith("none:"), task_id)
                self.assertEqual(change["source_evaluator_sha256"], row["evaluator_sha256"], task_id)
        self.assertEqual(sandboxed, 16)

    def test_interpreter_of_every_seed_is_recorded(self):
        interpreters = self.report["interpreters"]
        self.assertEqual(set(interpreters), {"arena", "task_authors"})
        self.assertIsNone(interpreters["arena"]["pandas"])  # why the Kaggle evaluators, which import pandas, ran elsewhere
        self.assertTrue(interpreters["task_authors"]["pandas"])
        for task_id, row in self.rows.items():
            needs_pandas = "py:pandas" in self.packages[task_id]["execution"]["suite"]["requires"]
            self.assertEqual(row["interpreter"], "task_authors" if needs_pandas else "arena", task_id)
        self.assertEqual(sum(row["interpreter"] == "task_authors" for row in self.rows.values()), 4)

    def test_no_seed_reaches_the_competition_record(self):
        compared = 0
        for task_id, row in self.rows.items():
            problem = load(f"suite/{task_id}/problem.json")
            best = problem["parameters"].get("best_known")
            if best is None:
                self.assertNotIn("best_known", row["result"], task_id)  # no reference value in what a search is told
                continue
            compared += 1
            self.assertEqual((row["result"]["best_known"], row["result"]["beats_best_known"]), (best, False), task_id)
            self.assertEqual(problem["state_of_the_art"]["value"], best, task_id)
            worse = row["score"] > best if problem["direction"] == "minimize" else row["score"] < best
            self.assertTrue(worse, f"{task_id}: seed {row['score']} against record {best}")
        self.assertEqual(compared, 8)

    def test_seeds_without_prepared_data_reproduce_the_recorded_scores(self):
        for task_id in ("competition-azspcs-topswops-97", "competition-azspcs-stepping-stones-31"):
            with self.subTest(task=task_id):
                row = self.rows[task_id]
                self.assertEqual(self.packages[task_id]["execution"]["suite"]["requires"], ["py:numpy"])
                result = evaluate_suite(ROOT, get_task(ROOT, task_id), timeout=100)
                self.assertEqual((result["status"], result["valid"]), ("completed", True))
                self.assertEqual((result["score"], result["evaluator_sha256"]), (row["score"], row["evaluator_sha256"]))

    def test_provenance_matches_the_files(self):
        provenance = load("validation/literature-competition-provenance.json")
        self.assertEqual(provenance["added_task_count"], 21)
        rows = {row["path"]: row for row in provenance["files"]}
        for path, row in rows.items():
            self.assertEqual(digest(path), row["sha256"], path)
            if row["origin"].startswith("identical copy"):
                self.assertEqual(row["sha256"], row["source_sha256"], path)
            elif row["origin"] == "adapted":
                self.assertTrue(row["note"] and row["sha256"] != row["source_sha256"], path)
            else:
                self.assertIn(row["origin"], ("written for this addition", "the target's own file, changed"), path)
                self.assertTrue(row["note"], path)
        for task_id in self.packages:  # every package file is accounted for, and no seed program was changed
            for name in PACKAGE_FILES:
                self.assertIn(f"suite/{task_id}/{name}", rows, task_id)
            self.assertEqual(rows[f"suite/{task_id}/initial_program.py"]["origin"], "identical copy", task_id)


if __name__ == "__main__":
    unittest.main()
