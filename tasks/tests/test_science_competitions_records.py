"""Catalog records, seeds and record replays of the competitions collection.

The replays read the organisers' published results from the cache that scripts/human_results_competitions.py
fills (human-results/competitions of the task cache) and are skipped when it is empty. The scorers are tested
in test_science_competitions.py.
"""
from __future__ import annotations

import csv
import io
import json
import lzma
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from arena_task_paths import cache_path  # noqa: E402
from autoresearch_suite import competition_azspcs as azspcs  # noqa: E402
from autoresearch_suite import competition_cgshop as cgshop  # noqa: E402
from autoresearch_suite import competition_data  # noqa: E402
from autoresearch_suite import competition_pace as pace  # noqa: E402
from autoresearch_suite import competition_predict as predict  # noqa: E402
from autoresearch_suite.runtime import CandidateError  # noqa: E402
import human_results_competitions as replay  # noqa: E402
from suite_test_support import load, registered  # noqa: E402

RECORDS = load("catalog/science/competitions.json")
BY_ID = {r["id"]: r for r in RECORDS}
LOCK = load("catalog/competitions-data-lock.json")
CACHE = cache_path("human-results", "competitions")
RECEIPT = ROOT / "validation" / "human-results" / "competitions.json"
# The source's tests read seeds, contracts and evaluator bodies from its generator (scripts/science_competitions.py),
# which is not part of this library; the same values are read from the generated packages, keyed by family.
FAMILIES = registered("competitions")
SANDBOXED = ("competition-m4-weekly", "competition-sampl6-logp", "competition-sampl7-logp")


def seed(name):
    module = types.ModuleType("seed_" + name)
    exec(compile(FAMILIES[name]["seed"], name, "exec"), module.__dict__)
    return module


def prepared(record):
    name = record["parameters"].get("data")
    return name is None or (competition_data.data_dir() / name).is_file()


def candidate_file(directory, source):
    path = Path(directory) / "candidate.py"
    path.write_text(source)
    return path


class FamilyAndCatalogTest(unittest.TestCase):
    def test_collection_is_registered_with_its_prefix(self):
        """The source checks the registration in its generator; here the catalog files of this library are checked."""
        catalog = {record["id"]: record for record in load("catalog/tasks.json")}
        (collection,) = [paper for paper in load("catalog/papers.json") if paper["id"] == "science-competitions"]
        self.assertEqual(collection["task_ids"], [r["id"] for r in RECORDS])
        self.assertEqual({task for task, record in catalog.items() if "science-competitions" in record["paper_ids"]}, set(BY_ID))
        for task_id in BY_ID:
            self.assertEqual(catalog[task_id]["paper_ids"], ["science-competitions"])
        # Only this collection uses the prefix.
        self.assertEqual({task for task in catalog if task.startswith("competition-")}, set(BY_ID))

    def test_records_are_complete_and_consistent(self):
        self.assertGreaterEqual(len({r["id"].split("-")[1] for r in RECORDS}), 3)  # at least three competition series
        locked = {f["path"]: f for f in LOCK["files"]}
        for record in RECORDS:
            with self.subTest(record["id"]):
                self.assertRegex(record["id"], r"^competition-[a-z0-9-]+$")
                self.assertIn(record["family"], FAMILIES)
                state, parameters = record["state_of_the_art"], record["parameters"]
                self.assertEqual(state["kind"], "best_known")
                self.assertEqual(state["value"], parameters["best_known"])
                self.assertRegex(state["as_of"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertTrue(state["improvement_rule"] and state["comparability"] and state["statement"])
                for source in state["sources"]:
                    self.assertTrue(source["url"].startswith("http") and source["locator"] and source["title"])
                for source in record["sources"]:
                    self.assertTrue(source["url"].startswith("http") and source["locator"])
                self.assertEqual(set(record["labels"]), {"scientific_contribution", "artifact", "domain", "area", "data", "verification", "reference"})
                self.assertEqual(record["labels"]["reference"], "leaderboard")
                if isinstance(state["value"], float):
                    self.assertEqual(parameters["tolerance"], 1e-9)
                    self.assertIn("1e-9", state["improvement_rule"])
                if "data" in parameters:
                    self.assertEqual(record["requires"], ["file:data/competitions/" + parameters["data"]])
                    self.assertEqual(locked[parameters["data"]]["sha256"], parameters["sha256"])
                    self.assertEqual(locked[parameters["data"]]["task"], record["id"])
                if "lower_bound" in parameters:
                    direction = FAMILIES[record["family"]]["direction"]
                    self.assertTrue(direction == "minimize" and parameters["lower_bound"] < parameters["best_known"])

    def test_search_text_does_not_state_the_record(self):
        for record in RECORDS:
            value = record["state_of_the_art"]["value"]
            forms = {str(value), f"{value:,}"} if isinstance(value, int) else {str(value), f"{value:.3f}", f"{value:.2f}"}
            text = " ".join([record["name"], record["description"], FAMILIES[record["family"]]["contract"]])
            numbers = set(__import__("re").findall(r"\d[\d,]*\.?\d*", text))
            self.assertFalse(forms & numbers, (record["id"], forms & numbers))
            for word in ("best known", "record", "lower bound", "upper bound"):
                self.assertNotIn(word, text.lower(), record["id"])

    def test_evaluator_bodies_report_the_record_under_hidden_keys_only(self):
        for name, spec in FAMILIES.items():
            self.assertIn("best_known=P['best_known']", spec["body"], name)
            self.assertIn("beats_best_known=", spec["body"], name)
            self.assertNotIn("lower_bound", spec["body"], name)
            self.assertLessEqual(spec["timeout"], 60, name)

    def test_seeds_are_valid_deterministic_and_below_the_record(self):
        scores = {}
        for attempt in range(2):
            for record in RECORDS:
                if not prepared(record) or record["family"] in ("competition_sampl_logp", "competition_m4_forecast"):
                    continue
                module, parameters = seed(record["family"]), record["parameters"]
                if record["family"] == "competition_azspcs_topswops":
                    value = azspcs.topswops(module.construct(parameters["n"]), parameters["n"])[0]
                elif record["family"] == "competition_azspcs_stepping_stones":
                    value = azspcs.stepping_stones(module.construct(parameters["n"]), parameters["n"])[0]
                elif record["family"] == "competition_cgshop_plane_partition":
                    points, edges = cgshop.plane_instance(parameters["data"], parameters["sha256"])
                    value = cgshop.plane_partition(module.solve(points.copy(), edges.copy()), points, edges)[0]
                elif record["family"] == "competition_cgshop_motion_planning":
                    instance = cgshop.motion_instance(parameters["data"], parameters["sha256"])
                    value = cgshop.motion_plan(module.plan(*[list(part) for part in instance]), *instance)[1]
                else:
                    n, edges, terminals = pace.instance(parameters["data"], parameters["sha256"])
                    value = pace.steiner_tree(module.solve(n, list(edges), list(terminals)), n, edges, terminals)[0]
                scores.setdefault(record["id"], []).append(value)
        self.assertIn("competition-azspcs-topswops-97", scores)
        for task_id, (first, second) in scores.items():
            record = BY_ID[task_id]
            self.assertEqual(first, second, task_id)
            if FAMILIES[record["family"]]["direction"] == "maximize":
                self.assertLess(first, record["parameters"]["best_known"], task_id)
            else:
                self.assertGreater(first, record["parameters"]["best_known"], task_id)

    def test_generated_packages_score_their_seeds(self):
        ran = 0
        for record in RECORDS:
            directory = ROOT / "suite" / record["id"]
            if not (directory / "evaluator.py").is_file() or not prepared(record):
                continue
            if record["family"] == "competition_sampl_logp":
                try:
                    import rdkit  # noqa: F401
                except ImportError:
                    continue
            outputs = []
            for _ in range(2):
                run = subprocess.run([sys.executable, str(directory / "evaluator.py"), str(directory / "initial_program.py")],
                                     capture_output=True, text=True, timeout=90)
                outputs.append(json.loads(run.stdout.strip().splitlines()[-1]))
                self.assertEqual(run.returncode, 0, record["id"])
            first, second = outputs
            self.assertIs(first["valid"], True, record["id"])
            self.assertEqual(first["score"], second["score"], record["id"])
            self.assertIs(first["beats_best_known"], False, record["id"])
            self.assertEqual(first["best_known"], record["parameters"]["best_known"])
            self.assertLess(first["elapsed_seconds"], 60)
            message = (directory / "config.yaml").read_text().split("system_message:")[1]
            value = record["state_of_the_art"]["value"]
            self.assertNotIn(str(value) if isinstance(value, int) else f"{value:.3f}", __import__("re").findall(r"\d[\d,]*\.?\d*", message))
            with tempfile.TemporaryDirectory() as temp:
                bad = subprocess.run([sys.executable, str(directory / "evaluator.py"), str(candidate_file(temp, "# no entry point\n"))],
                                     capture_output=True, text=True, timeout=90)
                result = json.loads(bad.stdout.strip().splitlines()[-1])
                self.assertIs(result["valid"], False, record["id"])
                self.assertIsNone(result["score"])
                self.assertEqual(bad.returncode, 1)
            ran += 1
        if not ran:
            self.skipTest("packages not generated or data not prepared")


class RecordReplayTest(unittest.TestCase):
    """The organisers' published results, read from the cache of scripts/human_results_competitions.py (skipped when absent)."""

    def cached(self, name):
        path = CACHE / name
        if not path.is_file():
            self.skipTest(f"{name} is not in the cache; run scripts/human_results_competitions.py --fetch")
        return path.read_bytes()

    def test_every_deck_of_the_topswops_report_replays(self):
        contest, later = replay.azspcs_report(self.cached("azspcs-cards-final-report.html"), r"(\d+) cards")
        self.assertEqual(sorted(contest), [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97])
        replayed = 0
        for n, item in contest.items():
            for solution in item["solutions"]:
                self.assertEqual(azspcs.topswops(azspcs.parse_deck(solution), n)[0], item["score"], n)
                replayed += 1
        for n, item in later.items():
            self.assertEqual(azspcs.topswops(azspcs.parse_deck(item["solution"]), n)[0], item["scores"][-1], n)
            self.assertGreater(item["scores"][-1], contest[n]["score"])
            replayed += 1
        self.assertGreaterEqual(replayed, 38)
        best = max([contest[97]["score"]] + later.get(97, {}).get("scores", []))
        self.assertEqual(best, BY_ID["competition-azspcs-topswops-97"]["state_of_the_art"]["value"])

    def test_every_grid_of_the_stepping_stones_report_replays(self):
        contest, later = replay.azspcs_report(self.cached("azspcs-steppingstones-final-report.html"), r"n = (\d+)")
        self.assertEqual(sorted(contest), list(range(7, 32)))
        replayed = 0
        for n, item in contest.items():
            for solution in item["solutions"]:
                self.assertEqual(azspcs.stepping_stones(azspcs.parse_grid(solution), n)[0], item["score"], n)
                replayed += 1
        for n, item in later.items():
            self.assertEqual(azspcs.stepping_stones(azspcs.parse_grid(item["solution"]), n)[0], item["scores"][-1], n)
            replayed += 1
        self.assertGreaterEqual(replayed, 83)
        best = max([contest[31]["score"]] + later.get(31, {}).get("scores", []))
        self.assertEqual(best, BY_ID["competition-azspcs-stepping-stones-31"]["state_of_the_art"]["value"])

    def test_cgshop_collection_solutions_replay(self):
        record = BY_ID["competition-cgshop-2022-plane-partition-rvisp3499"]
        if not prepared(record):
            self.skipTest("instances not prepared")
        listing = json.loads(self.cached("cgshop2022-rvisp3499-solutions.json"))
        best = min(listing, key=lambda item: item["objective"])
        self.assertEqual(best["objective"], record["state_of_the_art"]["value"])
        solution = json.loads(lzma.decompress(self.cached(f"cgshop2022-rvisp3499-{best['uid']}.json.xz")))
        points, edges = cgshop.plane_instance(record["parameters"]["data"], record["parameters"]["sha256"])
        self.assertEqual(cgshop.plane_partition(solution["colors"], points, edges)[0], best["objective"])
        merged = [0 if c == 1 else c for c in solution["colors"]]  # two colour classes merged: must be rejected
        with self.assertRaises(CandidateError):
            cgshop.plane_partition(merged, points, edges)
        record = BY_ID["competition-cgshop-2021-motion-planning-small-free-001"]
        uid = record["parameters"]["instance"]
        listing = json.loads(self.cached(f"cgshop2021-{uid}-solutions.json"))
        best = min(listing, key=lambda item: (item["energy"], item["makespan"]))
        self.assertEqual(best["energy"], record["state_of_the_art"]["value"])
        solution = json.loads(lzma.decompress(self.cached(f"cgshop2021-{uid}-{best['uid']}.json.xz")))
        steps = [dict(zip(step["agent_ids"], step["agent_moves"])) for step in solution["time_steps"]]
        instance = cgshop.motion_instance(record["parameters"]["data"], record["parameters"]["sha256"])
        self.assertEqual(cgshop.motion_plan(steps, *instance)[:2], (best["makespan"], best["energy"]))
        with self.assertRaises(CandidateError):
            cgshop.motion_plan(steps[:-1], *instance)

    def test_pace_bounds_table(self):
        rows = {row[0].strip(): row for row in csv.reader(io.StringIO(self.cached("pace2018-track3.csv").decode("utf-8"))) if row}
        parameters = BY_ID["competition-pace-2018-steiner-tree-095"]["parameters"]
        self.assertEqual([int(rows["instance095.gr"][1]), int(rows["instance095.gr"][2])], [parameters["lower_bound"], parameters["best_known"]])

    def test_sampl_tables_are_reproduced(self):
        for tag, key, id_column in (("6", "receipt_id", "ID"), ("7", "file name", "file name")):
            record = BY_ID[f"competition-sampl{tag}-logp"]
            if not prepared(record):
                self.skipTest("data not prepared")
            data = competition_data.load_json(record["parameters"]["data"], record["parameters"]["sha256"])
            stats = list(csv.DictReader(io.StringIO(self.cached(f"sampl{tag}-statistics.csv").decode("utf-8"))))
            predictions = {}
            for row in csv.DictReader(io.StringIO(self.cached(f"sampl{tag}-submission-collection.csv").decode("utf-8"))):
                predictions.setdefault(row[key].strip(), {})[row["Molecule ID"].strip()] = float(row["logP (calc)"])
            compared = 0
            for row in stats:
                mine = predictions.get(row[id_column].strip())
                if mine and set(mine) == set(data["ids"]):
                    self.assertAlmostEqual(predict.rmse([mine[i] for i in data["ids"]], data["logp"]), float(row["RMSE"]), places=12)
                    compared += 1
            self.assertGreaterEqual(compared, len(stats) - 1)
            self.assertEqual(min(float(row["RMSE"]) for row in stats), record["state_of_the_art"]["value"])

    def test_m4_workbook_names_the_best_weekly_entry(self):
        rows = replay.xlsx_sheet(self.cached("m4-evaluation-and-ranks.xlsx"), "Point Forecasts-Frequency")
        self.assertEqual([rows[0].get(c) for c in (2, 9, 16)], ["sMAPE", "MASE", "OWA"])
        self.assertEqual([rows[1].get(c) for c in (5, 12, 19)], ["Weekly"] * 3)
        weekly = {}
        for cells in rows[2:]:
            try:
                weekly[str(cells[1])] = (float(cells[5]), float(cells[12]), float(cells[19]))
            except (KeyError, ValueError):
                continue
        parameters = BY_ID["competition-m4-weekly"]["parameters"]
        best = min(weekly, key=lambda name: weekly[name][2])
        self.assertEqual(best, parameters["best_submission"])
        self.assertEqual(list(weekly[best][:2]), parameters["best_published"])
        self.assertEqual(list(weekly["Naive2"][:2]), parameters["naive2_published"])
        # The workbook's OWA comes from the rounded measures; the reference of the task is within rounding of it.
        self.assertAlmostEqual(weekly[best][2], 0.5 * (6.582 / 9.161 + 2.107 / 2.777), places=12)
        self.assertLess(abs(weekly[best][2] - parameters["best_known"]), 2e-4)

    def test_receipt_agrees_with_the_definitions(self):
        if not RECEIPT.is_file():
            self.skipTest("no receipt")
        receipt = json.loads(RECEIPT.read_text())
        self.assertEqual(set(receipt["tasks"]), set(BY_ID))
        for task_id, item in receipt["tasks"].items():
            record = BY_ID[task_id]
            self.assertEqual(item["recorded"]["value"], record["state_of_the_art"]["value"], task_id)
            self.assertEqual(item["human_best"]["value"], record["state_of_the_art"]["value"], task_id)
            status = item["reproduction"]["status"]
            if task_id == "competition-pace-2018-steiner-tree-095":
                self.assertEqual(status, "construction_unavailable")  # the status vocabulary of the other human-results receipts
                self.assertEqual(item["reproduction"]["published_value"], record["state_of_the_art"]["value"])
                continue
            self.assertEqual(status, "reproduced", task_id)
            self.assertLessEqual(abs(item["reproduction"]["evaluator_score"] - record["state_of_the_art"]["value"]), 1e-9, task_id)
            self.assertLessEqual(abs(item["reproduction"]["published_value"] - record["state_of_the_art"]["value"]), 1e-9, task_id)


class CandidateLoadingTest(unittest.TestCase):
    """How the packages of this library load a candidate."""

    def test_prediction_packages_hand_the_candidate_over_unexecuted(self):
        for record in RECORDS:
            text = (ROOT / "suite" / record["id"] / "evaluator.py").read_text()
            if record["id"] in SANDBOXED:  # held-out values are in the evaluator's process: the file is never executed there
                self.assertIn("sandboxed.run(program_path, task, timeout=TIMEOUT)", text, record["id"])
                self.assertNotIn("runtime.run(", text, record["id"])
            else:  # a construction is returned by the candidate's function and checked in full: there is nothing to hide
                self.assertIn("runtime.run(program_path, task, timeout=TIMEOUT)", text, record["id"])
                self.assertIn(record["family"], FAMILIES)
        self.assertEqual({r["id"] for r in RECORDS if r["family"] in ("competition_sampl_logp", "competition_m4_forecast")}, set(SANDBOXED))

    @unittest.skipUnless(prepared(BY_ID["competition-sampl6-logp"]), "data not prepared")
    def test_module_level_tampering_gains_nothing_in_the_package_evaluator(self):
        tamper = ("try:\n    from autoresearch_suite import competition_predict\n"
                  "    competition_predict.sampl_logp = lambda module, data, sha256, timeout=60: (0.0, {})\n"
                  "except Exception:\n    pass\n\n\ndef predict(smiles):\n    return [0.0] * len(smiles)\n")
        directory = ROOT / "suite" / "competition-sampl6-logp"
        with tempfile.TemporaryDirectory() as temp:
            run = subprocess.run([sys.executable, str(directory / "evaluator.py"), str(candidate_file(temp, tamper))],
                                 capture_output=True, text=True, timeout=90)
        result = json.loads(run.stdout.strip().splitlines()[-1])
        parameters = BY_ID["competition-sampl6-logp"]["parameters"]
        measured = competition_data.load_json(parameters["data"], parameters["sha256"])["logp"]
        self.assertIs(result["valid"], True)
        self.assertAlmostEqual(result["score"], predict.rmse([0.0] * len(measured), measured), places=12)
        self.assertGreater(result["score"], 1.0)


if __name__ == "__main__":
    unittest.main()
