"""The kaggle-<slug> community tasks: reference records, and the seeds on the prepared competition files.

RealDataTest runs the seeds on the prepared files and is skipped when scripts/prepare_kaggle.py has not been run.
The medal thresholds are compared with MLE-bench's medal rule, restated from openai/mle-bench at 507f92e1. The
fixture tests of these tasks are in test_kaggle_tables.py.
"""
from __future__ import annotations

import importlib.util
import json
import math
import statistics
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import kaggle_leaderboards  # noqa: E402,F401
from autoresearch_suite import kaggle_data, runtime, sandboxed  # noqa: E402,F401
from suite_test_support import package  # noqa: E402

# Requirements of the packages: pandas (evaluators, child process, derivation), scikit-learn and scipy (metrics, seeds).
MISSING = [name for name in ("pandas", "sklearn", "scipy") if importlib.util.find_spec(name) is None]
needs_packages = unittest.skipIf(MISSING, f"not installed: {', '.join(MISSING)}")
if not MISSING:
    import pandas as pd  # noqa: E402,F401
    from autoresearch_suite import kaggle_derive, kaggle_derive_tables as tables, kaggle_tasks  # noqa: E402,F401

TASKS = {"champs": "kaggle-champs-scalar-coupling", "lmsys": "kaggle-lmsys-chatbot-arena",
         "covertype": "kaggle-forest-cover-type-kernels-only", "bike": "kaggle-bike-sharing-demand"}
# The source reads seeds and contracts from its generator (scripts/families_kaggle.py), which is not part of this
# library; the same values are read from the generated packages.
PACKAGES = {name: package(task_id) for name, task_id in TASKS.items()}
SEEDS = {name: spec["seed"] for name, spec in PACKAGES.items()}


RNG = np.random.RandomState(11)


def mle_bench_thresholds(scores):
    """Grader.rank_score of mlebench/grade_helpers.py (507f92e1), restated: (gold, silver, bronze, median)."""
    num_teams = len(scores)

    def get_score_at_position(position):
        return scores[position - 1]
    if 1 <= num_teams < 100:
        gold, silver, bronze = (get_score_at_position(max(1, int(num_teams * 0.1))), get_score_at_position(max(1, int(num_teams * 0.2))),
                                get_score_at_position(max(1, int(num_teams * 0.4))))
    elif 100 <= num_teams < 250:
        gold, silver, bronze = (get_score_at_position(10), get_score_at_position(max(1, int(num_teams * 0.2))),
                                get_score_at_position(max(1, int(num_teams * 0.4))))
    elif 250 <= num_teams < 1000:
        gold, silver, bronze = get_score_at_position(10 + int(num_teams * 0.002)), get_score_at_position(50), get_score_at_position(100)
    else:
        gold, silver, bronze = (get_score_at_position(10 + int(num_teams * 0.002)), get_score_at_position(max(1, int(num_teams * 0.05))),
                                get_score_at_position(max(1, int(num_teams * 0.1))))
    return gold, silver, bronze, float(pd.Series(scores).median())


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        community = json.loads((ROOT / "catalog/community.json").read_text())
        (collection,) = [c for c in community["collections"] if c["supplemental_paper"]["id"] == "kaggle-competitions"]
        self.tasks = {t["id"]: t for t in collection["tasks"]}
        self.lock = {s["id"]: s for s in json.loads((ROOT / "catalog/kaggle-data-lock.json").read_text())["sources"]}
        self.upgrades = collection["evaluators"]   # new packages: declared with the collection, not in catalog/upgrades
        self.registered = {spec["family"]: spec for spec in PACKAGES.values()}

    @needs_packages
    def test_thresholds_follow_the_mle_bench_medal_rule(self):
        for n in (7, 40, 99, 100, 249, 250, 358, 999, 1000, 2739):
            for lower in (True, False):
                scores = sorted(np.round(RNG.rand(n) * 3, 5).tolist(), reverse=not lower)
                got = kaggle_leaderboards.thresholds(scores)
                gold, silver, bronze, median = mle_bench_thresholds(scores)
                self.assertEqual((got["gold"], got["silver"], got["bronze"]), (gold, silver, bronze), (n, lower))
                self.assertAlmostEqual(got["median"], median, places=12)
                self.assertEqual((got["teams"], got["lower_is_better"], got["best"]), (n, lower, scores[0]))
                self.assertEqual(got["median"], statistics.median(scores))
        with self.assertRaises(ValueError):
            kaggle_leaderboards.thresholds([0.1, 0.3, 0.2])

    def test_every_task_records_a_pinned_leaderboard(self):
        self.assertEqual(set(self.tasks), set(TASKS.values()))
        for task_id, task in self.tasks.items():
            with self.subTest(task=task_id):
                state = task["state_of_the_art"]
                board = state["leaderboard"]
                source = self.lock[board["lock_source"]]
                self.assertEqual(source.get("role"), "reference")
                self.assertRegex(source["url"], r"/[0-9a-f]{40}/")          # immutable revision
                self.assertEqual(board["sha256"], source["sha256"])
                self.assertEqual(state["value"], board["best"])
                self.assertEqual(task["execution"]["label_spec"]["reference"], "leaderboard")
                direction = task["evaluation"]["direction"]
                self.assertEqual(board["lower_is_better"], direction == "minimize")
                ordered = [board["best"], board["gold"], board["silver"], board["bronze"], board["median"]]
                self.assertEqual(ordered, sorted(ordered, reverse=direction == "maximize"))
                for key in ("statement", "as_of", "sources"):
                    self.assertTrue(state[key])

    def test_recorded_thresholds_equal_the_pinned_files_when_cached(self):
        cache = kaggle_data.raw_cache_dir()
        checked = 0
        for task in self.tasks.values():
            board = task["state_of_the_art"]["leaderboard"]
            source = self.lock[board["lock_source"]]
            path = cache / source["id"] / source["filename"]
            if not path.is_file():
                continue
            values = kaggle_leaderboards.thresholds(kaggle_leaderboards.read_scores(kaggle_leaderboards.fetch(source, cache)))
            self.assertEqual({k: board[k] for k in kaggle_leaderboards.KEYS}, values, task["id"])
            checked += 1
        if not checked:
            self.skipTest("pinned leaderboards not cached; run python3 scripts/kaggle_leaderboards.py --check")

    def test_reference_values_stay_out_of_what_a_search_sees(self):
        """Prompt (name, description, contract), seed, evaluator source and parameters carry no leaderboard value."""
        for task_id, task in self.tasks.items():
            with self.subTest(task=task_id):
                family = self.registered[self.upgrades[task_id]["family"]]
                board = task["state_of_the_art"]["leaderboard"]
                visible = [task["name"], task["description"], family["contract"], family["seed"], json.dumps(self.upgrades[task_id]["params"])]
                package = ROOT / "suite" / task_id
                visible += [(package / name).read_text() for name in ("config.yaml", "evaluator.py", "initial_program.py") if (package / name).is_file()]
                for key in ("best", "gold", "silver", "bronze", "median"):
                    text = repr(abs(board[key]))
                    if len(text.replace(".", "")) < 4:   # 1.0: too short to tell from ordinary numbers
                        continue
                    for blob in visible:
                        self.assertNotIn(text, blob, (key, text))
                for blob in visible:
                    self.assertNotIn("leaderboard", blob.lower())

    def test_tasks_run_on_one_thread_within_sixty_seconds(self):
        for task_id in self.tasks:
            spec = self.upgrades[task_id]
            self.assertEqual(spec["params"], {"budget_s": 60, "memory_mb": 3500, "threads": 1})
            contract = self.registered[spec["family"]]["contract"]
            self.assertIn("1 CPU thread", contract)
            self.assertNotIn("4 CPU threads", contract)
            self.assertIn("time_budget_s = 60", contract)


def prepared(task):
    lock = json.loads((ROOT / "catalog/kaggle-data-lock.json").read_text())
    return all((kaggle_data.data_dir() / f["path"]).is_file() for f in lock["files"] if f["task"] == task)


@needs_packages
class RealDataTest(unittest.TestCase):
    """Seeds on the prepared competition files (python3 scripts/prepare_kaggle.py --only champs lmsys covertype bike)."""

    def seed_run(self, task):
        if not prepared(task):
            self.skipTest(f"prepared data of {task} absent")
        path = Path(tempfile.mkdtemp(prefix="kaggle-seed-")) / f"seed_{task}.py"
        path.write_text(SEEDS[task])
        module = sandboxed.source_program(path, name=f"kaggle_seed_{task}")
        value, details = getattr(kaggle_tasks, task)(module, {"budget_s": 60, "memory_mb": 3500, "threads": 1})
        recorded = json.loads((ROOT / "validation/kaggle-checks.json").read_text())["tasks"][TASKS[task]]
        self.assertAlmostEqual(value, recorded["seed_score"], places=9)   # the seed is deterministic
        self.assertEqual(details["threads"], 1)
        self.assertLess(details["fit_predict_seconds"], 60)
        return value, details

    def test_champs_seed(self):
        value, details = self.seed_run("champs")
        self.assertEqual(details["test_couplings"], 463822)
        with np.load(kaggle_data.public_dir("champs") / "test.npz", allow_pickle=False) as data:
            self.assertNotIn("scalar_coupling_constant", data.files)

    def test_lmsys_seed(self):
        value, details = self.seed_run("lmsys")
        self.assertEqual(details["test_rows"], 5748)
        self.assertLess(value, math.log(3))   # better than uniform probabilities
        self.assertEqual(list(pd.read_csv(kaggle_data.public_dir("lmsys") / "test.csv", nrows=3).columns), tables.LMSYS_TEST_COLUMNS)

    def test_covertype_seed(self):
        value, details = self.seed_run("covertype")
        self.assertEqual(details["test_records"], 565892)
        with np.load(kaggle_data.public_dir("covertype") / "test.npz", allow_pickle=False) as data:
            self.assertEqual(data.files, ["features"])

    def test_bike_seed(self):
        value, details = self.seed_run("bike")
        self.assertEqual(details["test_hours"], 6493)
        self.assertEqual(list(pd.read_csv(kaggle_data.public_dir("bike") / "test.csv", nrows=3).columns), tables.BIKE_FEATURES)


if __name__ == "__main__":
    unittest.main()
