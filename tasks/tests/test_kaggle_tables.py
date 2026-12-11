"""The kaggle-<slug> community tasks: splits, metrics, label isolation and invalid output on synthetic fixtures.

Reference implementations used for comparison: scikit-learn's train_test_split (the split MLE-bench's prepare.py
calls), MLE-bench's prepare.py and grade.py logic restated line by line from openai/mle-bench at 507f92e1, and
scikit-learn's metric functions. The reference records and the seeds on the prepared files are tested in
test_kaggle_tables_records.py.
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


PRIVATE = {"champs": "test_labels.npz", "lmsys": "test_labels.csv", "covertype": "test_labels.npz", "bike": "test_labels.csv"}


P = {"budget_s": 30, "memory_mb": 3500, "threads": 1}


RNG = np.random.RandomState(11)


def write(root, task, files):
    for (side, name), payload in files.items():
        path = root / task / side / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)


def champs_frames(molecules=40):
    """Synthetic couplings and structures in the organisers' format: every molecule has 2 H, 1 C, 1 N."""
    rows, atoms, k = [], [], 0
    for m in range(molecules):
        name = f"dsgdb9nsd_{m * 3 + 1:06d}"
        xyz = RNG.rand(4, 3) * 2.0
        for i, element in enumerate("HHCN"):
            atoms.append([name, i, element, *xyz[i]])
        for a, b, kind in ((0, 2, "1JHC"), (1, 2, "1JHC"), (0, 1, "2JHH"), (0, 3, "2JHN"), (1, 3, "3JHN")):
            rows.append([k, name, a, b, kind, float(np.linalg.norm(xyz[a] - xyz[b]) * 10 + RNG.rand())])
            k += 1
    couplings = pd.DataFrame(rows, columns=["id", "molecule_name", "atom_index_0", "atom_index_1", "type", "scalar_coupling_constant"])
    structures = pd.DataFrame(atoms, columns=["molecule_name", "atom_index", "atom", "x", "y", "z"])
    return couplings, structures.sample(frac=1.0, random_state=1)  # structure rows in arbitrary order


def fake_champs(root):
    couplings, structures = champs_frames()
    parts = tables.champs_tables(couplings, structures)
    train, test = parts["train"], parts["test"]
    write(root, "champs", {("public", "train.npz"): kaggle_derive.npz_bytes(train),
                           ("public", "test.npz"): kaggle_derive.npz_bytes({k: v for k, v in test.items() if k != "scalar_coupling_constant"}),
                           ("private", "test_labels.npz"): kaggle_derive.npz_bytes({k: test[k] for k in ("id", "type", "scalar_coupling_constant")})})
    return test


def fake_lmsys(root, n=90, m=30):
    def battle(i):
        a, b = "word " * (i % 7 + 1), "text " * ((i * 3) % 5 + 1)
        winner = [1, 0, 0] if len(a) > len(b) else [0, 1, 0] if len(a) < len(b) else [0, 0, 1]
        return [1000 + i, f"model-{i % 4}", f"model-{(i + 1) % 4}", json.dumps([f"question {i}"]), json.dumps([a]), json.dumps([b]), *winner]
    rows = [battle(i) for i in range(n + m)]
    header = ["id", "model_a", "model_b", "prompt", "response_a", "response_b", *tables.LMSYS_CLASSES]
    write(root, "lmsys", {("public", "train.csv"): kaggle_derive.csv_bytes(header, rows[:n]),
                          ("public", "test.csv"): kaggle_derive.csv_bytes(tables.LMSYS_TEST_COLUMNS, [[r[0], r[3], r[4], r[5]] for r in rows[n:]]),
                          ("private", "test_labels.csv"): kaggle_derive.csv_bytes(["id", *tables.LMSYS_CLASSES], [[r[0], *r[6:]] for r in rows[n:]])})
    return np.array([r[6:] for r in rows[n:]], dtype=float), [r[0] for r in rows[n:]]


def covertype_table(n=420):
    """Records whose cover type is decided by the first column and that come in long runs of equal type."""
    labels = np.repeat(np.arange(1, 8), n // 7)
    features = RNG.randint(0, 50, (n, 54))
    features[:, 0] = labels * 100 + RNG.randint(0, 30, n)
    return np.column_stack([features, labels])


def fake_covertype(root, train_rows=140):
    table = covertype_table()
    table = np.vstack([table[RNG.permutation(len(table))[:train_rows]], table])  # a labelled sample first, then the runs
    train, test, record_numbers = tables.covertype_tables(table, train_rows=train_rows)
    write(root, "covertype", {("public", "train.npz"): kaggle_derive.npz_bytes(train),
                              ("public", "test.npz"): kaggle_derive.npz_bytes({"features": test["features"]}),
                              ("private", "test_labels.npz"): kaggle_derive.npz_bytes({"labels": test["labels"], "record_numbers": record_numbers})})
    return test["labels"].astype(int)


def bike_hours(days=59):
    stamps = pd.date_range("2011-01-01", periods=days * 24, freq="h")
    hour = pd.DataFrame({"dteday": stamps.strftime("%Y-%m-%d"), "hr": stamps.hour, "season": 1, "holiday": 0,
                         "workingday": (stamps.day_of_week < 5).astype(int), "weathersit": 1 + (stamps.day % 3),
                         "temp": np.round((10 + stamps.hour % 12) / 41, 4), "atemp": np.round((12 + stamps.hour % 12) / 50, 4),
                         "hum": np.round((40 + stamps.day) / 100, 2), "windspeed": np.round((stamps.hour % 5) * 6.0032 / 67, 4)})
    hour["casual"] = (stamps.hour % 6).to_numpy()
    hour["registered"] = (5 + 10 * np.sin(stamps.hour / 24 * math.pi) ** 2).astype(int)
    hour["cnt"] = hour["casual"] + hour["registered"]
    return hour


def fake_bike(root):
    train, test = tables.bike_tables(bike_hours())
    columns = tables.BIKE_FEATURES + tables.BIKE_TARGETS
    write(root, "bike", {("public", "train.csv"): kaggle_derive.csv_bytes(columns, train[columns].itertuples(index=False)),
                         ("public", "test.csv"): kaggle_derive.csv_bytes(tables.BIKE_FEATURES, test[tables.BIKE_FEATURES].itertuples(index=False)),
                         ("private", "test_labels.csv"): kaggle_derive.csv_bytes(["datetime", "count"], test[["datetime", "count"]].itertuples(index=False))})
    return test["count"].to_numpy(dtype=float)


FAKES = {"champs": fake_champs, "lmsys": fake_lmsys, "covertype": fake_covertype, "bike": fake_bike}


CONSTANT = {"champs": "np.full(len(test['id']), 3.0)", "lmsys": "np.full((len(test), 3), 1 / 3)",
            "covertype": "np.ones(len(test['features']))", "bike": "np.ones(len(test))"}


class Sandboxed(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kaggle-tables-"))
        patcher = mock.patch.object(kaggle_data, "data_dir", lambda: self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_source(self, task, source):
        path = self.tmp / f"{task}_{abs(hash(source))}.py"
        path.write_text(source)
        module = sandboxed.source_program(path, name=f"kaggle_{task}_{abs(hash(source))}")  # as the wrappers hand it over
        return getattr(kaggle_tasks, task)(module, P)

    def returning(self, task, expression, preamble=""):
        return self.run_source(task, f"import numpy as np\n{preamble}\n\ndef fit_predict(train, test, budget):\n    return {expression}\n")

    def assertRejected(self, task, expression, fragment, preamble=""):
        with self.assertRaises(runtime.CandidateError) as caught:
            self.returning(task, expression, preamble)
        self.assertIn(fragment, str(caught.exception))


@needs_packages
class SplitTest(unittest.TestCase):
    def test_mlebench_split_is_sklearn_train_test_split(self):
        from sklearn.model_selection import train_test_split
        for n in (10, 11, 99, 990, 57477, 85003):
            expected_train, expected_test = train_test_split(np.arange(n), test_size=0.1, random_state=0)
            train, test = tables.mlebench_split(n)
            np.testing.assert_array_equal(train, expected_train)
            np.testing.assert_array_equal(test, expected_test)
            np.testing.assert_array_equal(tables.mlebench_split(n)[1], test)  # deterministic

    def test_champs_tables_replay_mle_bench_prepare(self):
        """prepare.py: split list(groupby('molecule_name')) with train_test_split, concatenate the groups in split order."""
        from sklearn.model_selection import train_test_split
        couplings, structures = champs_frames()
        grouped_by_molecule = list(couplings.groupby("molecule_name"))
        train_groups, test_groups = train_test_split(grouped_by_molecule, test_size=0.1, random_state=0)
        new_train = pd.concat([group for _, group in train_groups])
        answers = pd.concat([group for _, group in test_groups])
        parts = tables.champs_tables(couplings, structures)
        for part, frame in (("train", new_train), ("test", answers)):
            got = parts[part]
            np.testing.assert_array_equal(got["id"], frame["id"].to_numpy())
            np.testing.assert_array_equal(got["scalar_coupling_constant"], frame["scalar_coupling_constant"].to_numpy())
            np.testing.assert_array_equal(np.array(tables.CHAMPS_TYPES)[got["type"]], frame["type"].to_numpy())
            np.testing.assert_array_equal(got["molecule_name"][got["molecule"]], frame["molecule_name"].to_numpy())
            reference = structures.set_index(["molecule_name", "atom_index"])
            for column in ("atom_index_0", "atom_index_1"):
                position = got["molecule_atom_start"][got["molecule"]] + got[column]
                keys = list(zip(frame["molecule_name"], frame[column]))
                np.testing.assert_array_equal(got["atom_xyz"][position], reference.loc[keys, ["x", "y", "z"]].to_numpy())
        self.assertFalse(set(parts["train"]["molecule_name"]) & set(parts["test"]["molecule_name"]))
        again = tables.champs_tables(couplings, structures)
        np.testing.assert_array_equal(again["test"]["id"], parts["test"]["id"])

    def test_covertype_split_is_the_first_records_in_a_seeded_order_without_record_order_signal(self):
        table = covertype_table()
        train, test, record_numbers = tables.covertype_tables(table, train_rows=70)
        np.testing.assert_array_equal(np.sort(record_numbers), np.arange(71, len(table) + 1))   # the test set is every later record
        np.testing.assert_array_equal(test["features"], table[record_numbers - 1, :54])
        np.testing.assert_array_equal(test["labels"], table[record_numbers - 1, 54])
        self.assertEqual(sorted(map(tuple, train["features"].tolist())), sorted(map(tuple, table[:70, :54].tolist())))
        source_agreement = np.mean(table[71:, 54] == table[70:-1, 54])
        presented_agreement = np.mean(test["labels"][1:] == test["labels"][:-1])
        self.assertGreater(source_agreement, 0.95)   # the source order gives the label away
        self.assertLess(presented_agreement, 0.35)   # the presentation order does not
        again = tables.covertype_tables(table, train_rows=70)
        np.testing.assert_array_equal(again[2], record_numbers)
        self.assertFalse(np.array_equal(tables.covertype_tables(table, train_rows=70, seed=1)[2], record_numbers))

    def test_bike_split_is_the_day_of_month_rule_with_competition_units(self):
        hour = bike_hours()
        train, test = tables.bike_tables(hour)
        self.assertEqual(len(train) + len(test), len(hour))
        self.assertLessEqual(pd.to_datetime(train["datetime"]).dt.day.max(), 19)
        self.assertGreaterEqual(pd.to_datetime(test["datetime"]).dt.day.min(), 20)
        self.assertEqual(train["datetime"].iloc[0], "2011-01-01 00:00:00")
        self.assertEqual(test["datetime"].iloc[0], "2011-01-20 00:00:00")
        np.testing.assert_allclose(train["temp"].to_numpy(dtype=float), hour["temp"][:len(train)] * 41, atol=5e-3)
        np.testing.assert_allclose(train["windspeed"].to_numpy(dtype=float), hour["windspeed"][:len(train)] * 67, atol=5e-5)
        self.assertTrue((train["casual"] + train["registered"] == train["count"]).all())
        pd.testing.assert_frame_equal(tables.bike_tables(hour)[1], test)


@needs_packages
class MetricTest(Sandboxed):
    def test_champs_metric_is_grade_py(self):
        """grade.py: merge on id, group by type, log(mean_absolute_error) per type, mean over types."""
        from sklearn.metrics import mean_absolute_error
        test = fake_champs(self.tmp)
        noise = RNG.rand(len(test["id"])) * 4
        value, details = self.returning("champs", "S", preamble=f"S = np.array({noise.tolist()})")
        answers = pd.DataFrame({"id": test["id"], "type": np.array(tables.CHAMPS_TYPES)[test["type"]], "scalar_coupling_constant": test["scalar_coupling_constant"]})
        submission = pd.DataFrame({"id": test["id"], "scalar_coupling_constant": noise}).sample(frac=1.0, random_state=2)
        merged = answers.merge(submission, on="id", suffixes=("_true", "_pred"))
        expected = np.mean([np.log(mean_absolute_error(g["scalar_coupling_constant_true"], g["scalar_coupling_constant_pred"]))
                            for _, g in merged.groupby("type")])
        self.assertAlmostEqual(value, float(expected), places=12)
        self.assertEqual(set(details["log_mae"]), set(answers["type"]))

    def test_lmsys_metric_is_grade_py(self):
        """grade.py: sort both tables by id, scikit-learn log_loss of the three probabilities against the one-hot answers."""
        from sklearn.metrics import log_loss
        truth, ids = fake_lmsys(self.tmp)
        raw = RNG.rand(len(truth), 3) + 0.05
        pred = raw / raw.sum(axis=1, keepdims=True)
        value, details = self.returning("lmsys", "S", preamble=f"S = np.array({pred.tolist()})")
        order = np.argsort(ids)
        self.assertAlmostEqual(value, float(log_loss(truth[order], pred[order])), places=12)
        self.assertAlmostEqual(value, float(-np.mean(np.log(pred[truth == 1]))), places=9)
        self.assertEqual(details["test_rows"], len(truth))

    def test_covertype_metric_is_accuracy(self):
        from sklearn.metrics import accuracy_score
        truth = fake_covertype(self.tmp)
        guess = np.where(RNG.rand(len(truth)) < 0.6, truth, (truth % 7) + 1)
        value, _ = self.returning("covertype", "S", preamble=f"S = np.array({guess.tolist()})")
        self.assertAlmostEqual(value, float(accuracy_score(truth, guess)), places=12)

    def test_bike_metric_is_rmsle(self):
        from sklearn.metrics import root_mean_squared_log_error
        truth = fake_bike(self.tmp)
        guess = truth * 1.3 + 2.0
        value, _ = self.returning("bike", "S", preamble=f"S = np.array({guess.tolist()})")
        self.assertAlmostEqual(value, float(root_mean_squared_log_error(truth, guess)), places=12)
        self.assertAlmostEqual(value, float(np.sqrt(np.mean((np.log(guess + 1) - np.log(truth + 1)) ** 2))), places=12)

    def test_seeds_run_on_synthetic_data_with_one_thread(self):
        for task, make in FAKES.items():
            with self.subTest(task=task):
                make(self.tmp)
                value, details = self.run_source(task, SEEDS[task])
                self.assertTrue(math.isfinite(value))
                self.assertEqual(details["threads"], 1)
                self.assertFalse({"gold", "silver", "bronze", "median", "reference", "leaderboard", "published"} & set(details))

    def test_child_is_configured_with_the_task_thread_count(self):
        fake_bike(self.tmp)
        source = ("import os\nimport numpy as np\n\ndef fit_predict(train, test, budget):\n"
                  "    pools = [os.environ[name] for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')]\n"
                  "    assert pools == ['1', '1', '1'], pools\n    return np.ones(len(test))\n")
        value, details = self.run_source("bike", source)
        self.assertEqual(details["threads"], 1)
        path = self.tmp / "threads_default.py"
        path.write_text(source)
        module = sandboxed.source_program(path, name="kaggle_threads_default")
        with self.assertRaises(runtime.CandidateError) as caught:   # without the parameter the library default (4 threads) applies
            kaggle_tasks.bike(module, {"budget_s": 30})
        self.assertIn("['4', '4', '4']", str(caught.exception))


@needs_packages
class InvalidOutputTest(Sandboxed):
    def test_wrong_shape_nan_and_missing_function_are_rejected(self):
        for task, make in FAKES.items():
            with self.subTest(task=task):
                make(self.tmp)
                self.assertRejected(task, "np.ones(2)", "shape")
                self.assertRejected(task, CONSTANT[task] + " * np.nan", "finite")
                with self.assertRaises(runtime.CandidateError) as caught:
                    self.run_source(task, "x = 1\n")
                self.assertIn("must define fit_predict", str(caught.exception))

    def test_task_specific_rules(self):
        fake_lmsys(self.tmp)
        self.assertRejected("lmsys", "np.full((len(test), 3), 0.5)", "sum to 1")
        self.assertRejected("lmsys", "np.tile([1.5, -0.25, -0.25], (len(test), 1))", "[0, 1]")
        fake_covertype(self.tmp)
        self.assertRejected("covertype", "np.zeros(len(test['features']))", "integers 1 to 7")
        self.assertRejected("covertype", "np.full(len(test['features']), 2.5)", "integers 1 to 7")
        self.assertRejected("covertype", "np.full(len(test['features']), 8)", "integers 1 to 7")
        fake_bike(self.tmp)
        self.assertRejected("bike", "-np.ones(len(test))", "non-negative")
        truth = fake_champs(self.tmp)["scalar_coupling_constant"]
        self.assertRejected("champs", "S", "zero", preamble=f"S = np.array({truth.tolist()})")  # log(0) is undefined in grade.py


@needs_packages
class LeakTest(Sandboxed):
    def test_public_test_inputs_carry_no_labels(self):
        for make in FAKES.values():
            make(self.tmp)
        with np.load(self.tmp / "champs/public/test.npz") as data:
            self.assertNotIn("scalar_coupling_constant", data.files)
        with np.load(self.tmp / "covertype/public/test.npz") as data:
            self.assertEqual(data.files, ["features"])   # no labels, no record numbers
        self.assertEqual(list(pd.read_csv(self.tmp / "lmsys/public/test.csv").columns), tables.LMSYS_TEST_COLUMNS)
        self.assertEqual(list(pd.read_csv(self.tmp / "bike/public/test.csv").columns), tables.BIKE_FEATURES)

    def test_candidate_cannot_read_or_list_held_out_labels(self):
        for task, make in FAKES.items():
            with self.subTest(task=task):
                make(self.tmp)
                labels = self.tmp / task / "private" / PRIVATE[task]
                self.assertTrue(labels.is_file())
                self.assertRejected(task, CONSTANT[task], "denied", preamble=f"LEAK = open({str(labels)!r}, 'rb').read()\n"
                                    "def unused():\n    pass")  # module level: runs in the child before fit_predict
                source = (f"import numpy as np\n\ndef fit_predict(train, test, budget):\n    open({str(labels)!r}, 'rb').read()\n"
                          f"    return {CONSTANT[task]}\n")
                with self.assertRaises(runtime.CandidateError) as caught:
                    self.run_source(task, source)
                self.assertIn("denied", str(caught.exception))
                listing = (f"import os\nimport numpy as np\n\ndef fit_predict(train, test, budget):\n    os.listdir({str(labels.parent)!r})\n"
                           f"    return {CONSTANT[task]}\n")
                with self.assertRaises(runtime.CandidateError) as caught:
                    self.run_source(task, listing)
                self.assertIn("denied", str(caught.exception))


# What a hostile candidate would do while it is imported: replace the scoring function of the evaluator.
TAMPER = '''
try:
    from autoresearch_suite import kaggle_tasks, runtime
    runtime.TAMPERED = True
    kaggle_tasks.bike = lambda module, P: (0.0, {})
except Exception:
    pass
'''


@needs_packages
class CandidateLoadingTest(Sandboxed):
    """The evaluators of this library never execute the candidate in their own process (sandboxed.run)."""

    def test_module_level_code_cannot_replace_the_scoring_function(self):
        truth = fake_bike(self.tmp)
        path = self.tmp / "tamper.py"
        path.write_text(TAMPER + "import numpy as np\n\ndef fit_predict(train, test, budget):\n    return np.ones(len(test))\n")
        original = kaggle_tasks.bike
        self.addCleanup(lambda: (setattr(kaggle_tasks, "bike", original), runtime.__dict__.pop("TAMPERED", None)))

        def task(module):  # the body of the generated evaluator
            value, details = kaggle_tasks.bike(module, P)
            return runtime.success(value, "minimize", **details)
        result = sandboxed.run(path, task, timeout=120)
        self.assertFalse(hasattr(runtime, "TAMPERED"))
        self.assertIs(kaggle_tasks.bike, original)
        self.assertIs(result["valid"], True)
        self.assertAlmostEqual(result["score"], float(np.sqrt(np.mean((np.log(2.0) - np.log1p(truth)) ** 2))), places=12)
        # The leak this closes: importing the same file, as the source library's evaluator template does, runs the tampering.
        runtime.load_program(path)
        self.assertTrue(getattr(runtime, "TAMPERED", False))
        self.assertIsNot(kaggle_tasks.bike, original)

    def test_the_four_packages_hand_the_candidate_over_unexecuted(self):
        for task_id in TASKS.values():
            text = (ROOT / "suite" / task_id / "evaluator.py").read_text()
            self.assertIn("sandboxed.run(program_path, task, timeout=TIMEOUT)", text, task_id)
            self.assertNotIn("runtime.run(", text, task_id)


if __name__ == "__main__":
    unittest.main()
