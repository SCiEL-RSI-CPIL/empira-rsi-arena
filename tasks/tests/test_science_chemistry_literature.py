"""Chemistry-literature collection: split logic, derivations, metrics, label hiding and invalid outputs on fixtures.

The catalog records, the prepared data and the seed runs are tested in test_science_chemistry_literature_data.py.
Candidates reach the scoring functions as this library's evaluators hand them over: a file whose statements
have not been executed (sandboxed.source_program); the last class shows what that prevents.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))
sys.path.insert(0, str(ROOT / "tests"))
from autoresearch_suite import chemlit_common, chemlit_property, chemlit_reactions, chemlit_sources, runtime, sandboxed  # noqa: E402
from autoresearch_suite.runtime import CandidateError  # noqa: E402
from suite_test_support import source_candidate as candidate  # noqa: E402

try:
    import rdkit  # noqa: F401
    HAVE_RDKIT = True
except ImportError:
    HAVE_RDKIT = False


def tiny_dataset(n=10):
    """A property dataset with recognisable numbers: values 1000.5 + i, reference estimates 7000.25 + i."""
    return {"dataset": "freesolv", "property": "test property", "unit": "unit", "n_folds": 5,
            "items": [{"id": f"m{i}", "smiles": "C" * (i + 1) + "O", "name": f"molecule {i}"} for i in range(n)],
            "values": [1000.5 + i for i in range(n)], "folds": [i % 5 for i in range(n)],
            "reference": {"gaff_alchemical_calculation": [7000.25 + i for i in range(n)]}}


MEAN = "def predict(train_inputs, train_values, test_inputs, info):\n    return [sum(train_values) / len(train_values)] * len(test_inputs)\n"


class SplitTests(unittest.TestCase):
    def test_fold_assignment_is_deterministic_grouped_and_balanced(self):
        keys = [f"group-{i % 23}" for i in range(100)]
        folds = chemlit_sources.fold_assignment(keys, 5, "salt")
        self.assertEqual(folds, chemlit_sources.fold_assignment(keys, 5, "salt"))
        self.assertEqual(len({(k, f) for k, f in zip(keys, folds)}), 23)  # one fold per group
        groups_per_fold = [len({k for k, f in zip(keys, folds) if f == fold}) for fold in range(5)]
        self.assertEqual(sorted(groups_per_fold), [4, 4, 5, 5, 5])
        shuffled = keys[::-1]
        self.assertEqual(dict(zip(shuffled, chemlit_sources.fold_assignment(shuffled, 5, "salt"))), dict(zip(keys, folds)))
        self.assertNotEqual(folds, chemlit_sources.fold_assignment(keys, 5, "other salt"))

    def test_fold_assignment_follows_the_documented_hash_order(self):
        keys = ["a", "b", "c", "d", "e", "f"]
        order = sorted(keys, key=lambda k: hashlib.sha256(f"s:{k}".encode()).hexdigest())
        expected = {k: position % 3 for position, k in enumerate(order)}
        self.assertEqual(chemlit_sources.fold_assignment(keys, 3, "s"), [expected[k] for k in keys])
        with self.assertRaises(ValueError):
            chemlit_sources.fold_assignment(["a", "b"], 3)

    def test_fold_indices_partition_the_items(self):
        parts = chemlit_common.fold_indices([0, 1, 2, 0, 1, 2, 2], 3)
        self.assertEqual(sorted(i for _, test in parts for i in test), list(range(7)))
        for train, test in parts:
            self.assertFalse(set(train) & set(test))
            self.assertEqual(sorted(train + test), list(range(7)))
        with self.assertRaises(ValueError):
            chemlit_common.fold_indices([0, 0, 2], 3)

    @unittest.skipUnless(HAVE_RDKIT, "RDKit is needed for molecule identity")
    def test_the_same_molecule_written_twice_gets_one_group(self):
        keys = chemlit_sources.molecule_group_keys(["OCC", "CCO", "c1ccccc1", "C1=CC=CC=C1", "CC"])
        self.assertEqual(keys, ["CCO", "CCO", "C1=CC=CC=C1", "C1=CC=CC=C1", "CC"])
        with self.assertRaises(ValueError):
            chemlit_sources.molecule_group_keys(["not a molecule"])

    @unittest.skipUnless(HAVE_RDKIT, "RDKit is needed for molecule identity")
    def test_reactions_of_one_reactant_and_reverse_pairs_share_a_group(self):
        methanol_a, methanol_b = "[C:1]([H:2])([H:3])([H:4])[O:5][H:6]", "[O:1]([H:2])[C:3]([H:4])([H:5])[H:6]"
        enol, aldehyde = "[C:1]([H:3])([H:4])=[C:2]([H:5])[O:6][H:7]", "[C:1]([H:3])([H:4])([H:7])[C:2]([H:5])=[O:6]"
        reactants = [methanol_a, methanol_b, enol, aldehyde, "[H:1][C:2]#[N:3]"]
        products = ["[C:1]([H:2])([H:3])=[O:5].[H:4][H:6]", "[O:1]=[C:3]([H:4])[H:5].[H:2][H:6]", aldehyde, enol, "[C-:2]#[N+:3][H:1]"]
        keys = chemlit_sources.reaction_group_keys(reactants, products)
        self.assertEqual(keys[0], keys[1])  # same reactant, different atom numbering
        self.assertEqual(keys[2], keys[3])  # a reaction and its exact reverse
        self.assertEqual(len(set(keys)), 3)


class DeriverTests(unittest.TestCase):
    @unittest.skipUnless(HAVE_RDKIT, "RDKit is needed for molecule identity")
    def test_freesolv_rows_keep_measurement_and_calculation_apart(self):
        lines = ["# Hydration free energy database test"] + [
            f"mobley_{i}; {'C' * (i + 1)}O; name {i}; {-1.0 - i}; 0.6; {-2.0 - i}; 0.03; ref; ref; note" for i in range(6)]
        data = json.loads(chemlit_sources.derive_freesolv({"freesolv-database": "\n".join(lines).encode()}))
        self.assertEqual(data["values"], [-1.0 - i for i in range(6)])
        self.assertEqual(data["reference"]["gaff_alchemical_calculation"], [-2.0 - i for i in range(6)])
        self.assertEqual(sorted(set(data["folds"])), [0, 1, 2, 3, 4])
        self.assertEqual(set(data["items"][0]), {"id", "smiles", "name"})
        with self.assertRaises(ValueError):
            chemlit_sources.derive_freesolv({"freesolv-database": b"mobley_1; CO; methanol; -5.1\n"})
        with self.assertRaises(ValueError):
            chemlit_sources.derive_freesolv({"freesolv-database": "\n".join(lines[:6] + [lines[6].replace("; -6.0;", "; n/a;")]).encode()})

    @unittest.skipUnless(HAVE_RDKIT, "RDKit is needed for molecule identity")
    def test_esol_duplicates_share_a_fold_and_photoswitch_rows_without_target_are_dropped(self):
        header = "Compound ID,ESOL predicted log solubility in mols per litre,Minimum Degree,Molecular Weight,Number of H-Bond Donors,Number of Rings,Number of Rotatable Bonds,Polar Surface Area,measured log solubility in mols per litre,smiles"
        smiles = ["OCC", "CCO ", "CCC", "CCCC", "CCCCC", "CCCCCC", "CCCCCCC"]
        rows = [f"compound {i},{-1.5 - i},1,46.0,1,0,0,20.2,{-1.0 - i},{s}" for i, s in enumerate(smiles)]
        data = json.loads(chemlit_sources.derive_esol({"esol-delaney-processed": "\n".join([header] + rows).encode()}))
        self.assertEqual(data["folds"][0], data["folds"][1])
        self.assertEqual(data["items"][1]["smiles"], "CCO")
        self.assertEqual(data["reference"]["esol_equation"][2], -3.5)
        columns = ["", "SMILES", chemlit_sources.PHOTOSWITCH_TARGET] + list(chemlit_sources.PHOTOSWITCH_TDDFT.values())
        table = [",".join(columns)] + [f"{i},{'C' * (i + 1)}N=NC,{300 + i if i != 2 else ''},{310 + i if i < 2 else ''}," for i in range(7)]
        data = json.loads(chemlit_sources.derive_photoswitch({"photoswitch-dataset": "\n".join(table).encode()}))
        self.assertEqual(len(data["values"]), 6)
        self.assertEqual(data["reference"]["cam_b3lyp"][:3], [310.0, 311.0, None])
        self.assertEqual(data["reference"]["pbe0"], [None] * 6)

    @unittest.skipUnless(HAVE_RDKIT, "RDKit is needed for molecule identity")
    def test_barrier_reactions_are_grouped_by_reactant(self):
        reactions = [
            ("[C:1]([H:2])([H:3])([H:4])[O:5][H:6]", "[C:1]([H:2])([H:3])=[O:5].[H:4][H:6]"),
            ("[O:1]([H:2])[C:3]([H:4])([H:5])[H:6]", "[O:1]=[C:3]([H:4])[H:5].[H:2][H:6]"),
            ("[C:1]([H:3])([H:4])=[C:2]([H:5])[O:6][H:7]", "[C:1]([H:3])([H:4])([H:7])[C:2]([H:5])=[O:6]"),
            ("[C:1]([H:3])([H:4])([H:7])[C:2]([H:5])=[O:6]", "[C:1]([H:3])([H:4])=[C:2]([H:5])[O:6][H:7]"),
            ("[H:1][C:2]#[N:3]", "[C-:2]#[N+:3][H:1]"),
            ("[O:1]([H:2])[H:3]", "[O:1][H:2].[H:3]"),
            ("[N:1]([H:2])([H:3])[H:4]", "[N:1]([H:2])[H:3].[H:4]"),
            ("[C:1]([H:3])([H:4])([H:5])[C:2]([H:6])([H:7])[O:8][H:9]", "[C:1]([H:3])([H:4])([H:5])[C:2]([H:6])=[O:8].[H:7][H:9]"),
        ]
        text = "idx,rsmi,psmi,ea,dh\n" + "\n".join(f"{i},{r},{p},{50.0 + i},{10.0}" for i, (r, p) in enumerate(reactions))
        data = json.loads(chemlit_sources.derive_barriers({"grambow-wb97xd3": text.encode()}))
        self.assertEqual(data["folds"][0], data["folds"][1])
        self.assertEqual(data["folds"][2], data["folds"][3])
        self.assertEqual(sorted(set(data["folds"])), [0, 1, 2, 3, 4])
        self.assertEqual(set(data["items"][0]), {"id", "reactant", "product"})  # the reaction enthalpy is not kept
        self.assertEqual(data["values"][3], 53.0)


class MetricTests(unittest.TestCase):
    def test_error_metrics(self):
        metrics = chemlit_common.error_metrics([1.0, 2.0, 3.0, 4.0], [1.5, 2.0, 2.0, 6.0])
        self.assertAlmostEqual(metrics["mae"], (0.5 + 0 + 1 + 2) / 4)
        self.assertAlmostEqual(metrics["rmse"], math.sqrt((0.25 + 0 + 1 + 4) / 4))
        self.assertAlmostEqual(metrics["mean_signed_error"], (0.5 + 0 - 1 + 2) / 4)
        self.assertAlmostEqual(metrics["r2"], 1 - 5.25 / 5.0)
        self.assertEqual(metrics["n"], 4)

    def test_metrics_agree_with_scikit_learn(self):
        try:
            from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        except ImportError:
            self.skipTest("scikit-learn is optional")
        rng = np.random.default_rng(3)
        y, p = rng.normal(size=300), rng.normal(size=300)
        metrics = chemlit_common.error_metrics(y, p)
        self.assertAlmostEqual(metrics["mae"], mean_absolute_error(y, p), places=12)
        self.assertAlmostEqual(metrics["rmse"], math.sqrt(mean_squared_error(y, p)), places=12)
        self.assertAlmostEqual(metrics["r2"], r2_score(y, p), places=12)

    def test_pooled_score_and_training_mean_baseline(self):
        data = tiny_dataset()

        def zeros(module, entry, arguments, **kwargs):
            return [0.0] * len(arguments[2])
        with mock.patch.object(chemlit_property, "load", return_value=data), \
                mock.patch.object(chemlit_common.chem_sandbox, "run_candidate", side_effect=zeros):
            score, details = chemlit_property.property_score(types.SimpleNamespace(), "freesolv")
        values = np.array(data["values"])
        self.assertAlmostEqual(score, math.sqrt(np.mean(values ** 2)))  # pooled over all ten items
        self.assertEqual(details["n"], 10)
        self.assertEqual([row["n"] for row in details["folds"]], [2] * 5)
        baseline = [np.mean([v for j, v in enumerate(values) if j % 5 != i % 5]) for i in range(10)]
        self.assertAlmostEqual(details["train_mean_predictor_rmse"], math.sqrt(np.mean((values - baseline) ** 2)))

    def test_reference_scores_use_the_task_metric_on_the_same_items(self):
        data = tiny_dataset()
        data["reference"]["gaff_alchemical_calculation"][3] = None
        with mock.patch.object(chemlit_property, "load", return_value=data):
            scores = chemlit_property.reference_scores("freesolv")["gaff_alchemical_calculation"]
        self.assertEqual(scores["n"], 9)
        self.assertAlmostEqual(scores["rmse"], 5999.75)
        self.assertAlmostEqual(scores["mean_signed_error"], 5999.75)


class BudgetTests(unittest.TestCase):
    def test_calls_share_one_wall_clock_budget(self):
        now = [0.0]
        budget = chemlit_common.TimeBudget(100, clock=lambda: now[0])
        self.assertEqual(budget.limit(40), 40)
        now[0] = 75.0
        self.assertEqual(budget.limit(40), 25.0)
        now[0] = 99.5
        with self.assertRaises(CandidateError):
            budget.limit(40)

    def test_a_candidate_that_uses_up_the_budget_is_invalid(self):
        slow = candidate("import time\ndef predict(train_inputs, train_values, test_inputs, info):\n    time.sleep(1.6)\n    return [0.0] * len(test_inputs)\n")
        with mock.patch.object(chemlit_property, "load", return_value=tiny_dataset()):
            with self.assertRaises(CandidateError):
                chemlit_property.property_score(slow, "freesolv", budget=chemlit_common.TimeBudget(3.0))


class LabelHidingTests(unittest.TestCase):
    def test_candidate_arguments_contain_no_held_out_or_reference_values(self):
        data = tiny_dataset()
        calls = []

        def record(module, entry, arguments, **kwargs):
            calls.append((entry, json.loads(json.dumps(arguments)), kwargs))
            return [0.0] * len(arguments[2])
        with mock.patch.object(chemlit_property, "load", return_value=data), \
                mock.patch.object(chemlit_common.chem_sandbox, "run_candidate", side_effect=record):
            chemlit_property.property_score(types.SimpleNamespace(), "freesolv")
        self.assertEqual(len(calls), 5)
        for fold, (entry, (train_inputs, train_values, test_inputs, info), kwargs) in enumerate(calls):
            held_out = [v for i, v in enumerate(data["values"]) if i % 5 == fold]
            self.assertEqual(entry, "predict")
            self.assertEqual(train_values, [v for i, v in enumerate(data["values"]) if i % 5 != fold])
            self.assertEqual([m["smiles"] for m in test_inputs], [item["smiles"] for i, item in enumerate(data["items"]) if i % 5 == fold])
            self.assertTrue(all(set(m) == {"smiles", "name"} for m in train_inputs + test_inputs))
            text = json.dumps([train_inputs, train_values, test_inputs, info])
            for value in held_out:
                self.assertNotIn(str(value), text)
            self.assertNotIn("7000.25", text)  # the stored reference estimates never leave the evaluator
            self.assertNotIn("700", text)
            self.assertEqual((info["fold"], info["n_train"], info["n_test"]), (fold, 8, 2))
            self.assertEqual(kwargs["threads"], 1)
            self.assertLessEqual(kwargs["wall_seconds"], chemlit_property.PER_CALL_SECONDS)

    def test_reaction_inputs_are_whitelisted(self):
        barrier = {"items": [{"id": "rxn-1", "reactant": "A", "product": "B", "dh": 3.0}]}
        self.assertEqual(chemlit_reactions.barrier_inputs(barrier), [{"reactant": "A", "product": "B"}])
        item = {"id": "deoxyf-001", "yield": 42.0, "descriptors": {"x": 1.0}, **{field: field for field in chemlit_reactions.REACTION_FIELDS}}
        public = chemlit_reactions.deoxyfluorination_inputs({"items": [item]})[0]
        self.assertEqual(set(public), set(chemlit_reactions.REACTION_FIELDS) | {"descriptors"})

    def test_sandboxed_candidate_cannot_read_prepared_data_or_the_library_or_start_processes(self):
        # The probe stands for prepared data. It is written below a temporary task cache, not below the real one.
        cache = tempfile.TemporaryDirectory()
        self.addCleanup(cache.cleanup)
        redirect = mock.patch.dict(os.environ, {"ARENA_TASK_CACHE_DIR": cache.name})
        redirect.start()
        self.addCleanup(redirect.stop)
        target = chemlit_common.data_dir() / "probe.txt"
        source = f'''
import os
def run(values):
    out = {{"sum": sum(values), "threads": os.environ.get("OMP_NUM_THREADS")}}
    for name, action in (("data", lambda: open({str(target)!r}).read()),
                         ("listing", lambda: os.listdir({str(target.parent)!r})),
                         ("library", lambda: open({str(Path(chemlit_property.__file__))!r}).read()),
                         ("process", lambda: os.system("true")),
                         ("network", lambda: __import__("socket").create_connection(("example.org", 80), timeout=1))):
        try:
            action()
            out[name] = "allowed"
        except PermissionError:
            out[name] = "denied"
    return out
'''
        target.parent.mkdir(parents=True, exist_ok=True)
        created = not target.exists()
        if created:
            target.write_text("secret")
        try:
            result = chemlit_common.call(candidate(source), "run", [[1, 2, 3]], chemlit_common.TimeBudget(60), 30)
        finally:
            if created:
                target.unlink()
        self.assertEqual(result, {"sum": 6, "threads": "1", "data": "denied", "listing": "denied", "library": "denied",
                                  "process": "denied", "network": "denied"})


class InvalidOutputTests(unittest.TestCase):
    def score(self, source):
        with mock.patch.object(chemlit_property, "load", return_value=tiny_dataset()):
            return chemlit_property.property_score(candidate(source), "freesolv")

    def test_valid_candidate_is_scored(self):
        score, details = self.score(MEAN)
        self.assertAlmostEqual(score, details["train_mean_predictor_rmse"], places=12)

    def test_wrong_length_nan_and_non_numbers_are_rejected(self):
        head = "def predict(train_inputs, train_values, test_inputs, info):\n    "
        for body, message in (("return [0.0] * (len(test_inputs) - 1)", "shape"), ("return [float('nan')] * len(test_inputs)", ""),
                              ("return [float('inf')] * len(test_inputs)", ""), ("return ['high'] * len(test_inputs)", "numbers"),
                              ("return {'predictions': [0.0] * len(test_inputs)}", "list"), ("return None", ""),
                              ("return [[0.0] * len(test_inputs)]", "shape"), ("raise RuntimeError('broken')", "broken")):
            with self.subTest(body=body):
                with self.assertRaises(CandidateError) as caught:
                    self.score(head + body + "\n")
                self.assertIn(message, str(caught.exception))

    def test_missing_entry_point_is_rejected(self):
        with self.assertRaises(CandidateError):
            self.score("def fit(*args):\n    return []\n")


# What a hostile candidate would do while it is imported: replace the scoring function of the evaluator.
TAMPER = '''
try:
    from autoresearch_suite import chemlit_property, runtime
    runtime.TAMPERED = True
    chemlit_property.property_score = lambda module, dataset, budget=None: (0.0, {})
except Exception:
    pass
'''


class CandidateIsolationTests(unittest.TestCase):
    """The evaluators of this library never execute the candidate in their own process (sandboxed.run)."""

    def evaluate(self, source):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "candidate.py"
        path.write_text(source)

        def task(module):  # the body of the generated evaluators
            score, details = chemlit_property.property_score(module, "freesolv")
            return runtime.success(score, "minimize", **details)
        with mock.patch.object(chemlit_property, "load", return_value=tiny_dataset()):
            return sandboxed.run(path, task, timeout=60), path

    def test_module_level_code_cannot_replace_the_scoring_function(self):
        original = chemlit_property.property_score
        self.addCleanup(lambda: (setattr(chemlit_property, "property_score", original), runtime.__dict__.pop("TAMPERED", None)))
        honest, _ = self.evaluate(MEAN)
        hostile, path = self.evaluate(TAMPER + MEAN)
        self.assertFalse(hasattr(runtime, "TAMPERED"))
        self.assertIs(chemlit_property.property_score, original)
        self.assertEqual((honest["valid"], hostile["valid"]), (True, True))
        self.assertEqual(hostile["score"], honest["score"])
        self.assertGreater(hostile["score"], 0.0)
        # The leak this closes: importing the same file, as the source library's evaluator template does, runs the tampering.
        runtime.load_program(path)
        self.assertTrue(getattr(runtime, "TAMPERED", False))
        self.assertIsNot(chemlit_property.property_score, original)

    def test_the_five_packages_hand_the_candidate_over_unexecuted(self):
        packages = sorted((ROOT / "suite").glob("science-chemlit-*/evaluator.py"))
        self.assertEqual(len(packages), 5)
        for path in packages:
            text = path.read_text()
            self.assertIn("sandboxed.run(program_path, task, timeout=TIMEOUT)", text, path.parent.name)
            self.assertNotIn("runtime.run(", text, path.parent.name)


if __name__ == "__main__":
    unittest.main()
