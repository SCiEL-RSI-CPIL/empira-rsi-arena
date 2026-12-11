"""Physical chemistry collection: metrics, split derivations, data lock, label hiding and invalid outputs on fixtures.

The catalog records, the prepared data and the seed runs are tested in test_science_physical_chemistry_data.py.
Candidates reach the scoring functions as this library's evaluators hand them over: a file whose statements
have not been executed (sandboxed.source_program); the last class shows what that prevents.
"""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))
sys.path.insert(0, str(ROOT / "tests"))
from arena_task_paths import cache_path  # noqa: E402
from autoresearch_suite import (chem_sandbox, physchem_common, physchem_forcefields, physchem_property,  # noqa: E402
                                physchem_sources, runtime, sandboxed)
from autoresearch_suite.runtime import CandidateError  # noqa: E402
from suite_test_support import source_candidate as candidate  # noqa: E402

LOCK = json.loads((ROOT / "catalog" / "physical_chemistry-data-lock.json").read_text())
PREPARED = all((physchem_common.data_dir() / d["path"]).is_file() for d in LOCK["derived"])


SENTINEL = 987654.25  # held-out values of the fixtures; must never appear in what a candidate receives


def property_fixture(n_train=6, n_test=3):
    """A tiny polymer-Tg-like file whose held-out targets are sentinels."""
    inputs = [{"smiles_a": f"[Th]C{'C' * k}[Lr]", "smiles_b": None, "percent_a": 100.0, "percent_b": 0.0}
              for k in range(n_train + n_test)]
    targets = [300.0 + k for k in range(n_train)] + [SENTINEL + k for k in range(n_test)]
    return {"inputs": inputs, "tg_k": targets, "train": list(range(n_train)), "test": list(range(n_train, n_train + n_test))}


def rmd17_fixture(n_train=4, n_test=3, atoms=3):
    rng = np.random.default_rng(0)
    train = {"coords": rng.normal(size=(n_train, atoms, 3)).tolist(), "energies": rng.normal(size=n_train).tolist(),
             "forces": rng.normal(size=(n_train, atoms, 3)).tolist()}
    test = {"coords": rng.normal(size=(n_test, atoms, 3)).tolist(), "energies": [SENTINEL + k for k in range(n_test)],
            "forces": (SENTINEL + rng.normal(size=(n_test, atoms, 3))).tolist()}
    return {"molecule": "fixture", "atomic_numbers": [8, 1, 1], "units": {}, "train": train, "test": test}


MEAN_PREDICTOR = ("def predict(train_inputs, train_targets, test_inputs, info):\n"
                  "    return [sum(train_targets) / len(train_targets)] * len(test_inputs)\n")


ZERO_FIELD = ("def fit_predict(train, test_coords, info):\n"
              "    return {'energies': [0.0] * len(test_coords), 'forces': [[[0.0, 0.0, 0.0] for _ in frame] for frame in test_coords]}\n")


class MetricTests(unittest.TestCase):
    def test_regression_summary(self):
        y, p = np.array([1.0, 2.0, 3.0, 4.0]), np.array([1.5, 2.0, 2.0, 5.0])
        summary = physchem_common.regression_summary(y, p)
        self.assertAlmostEqual(summary["mae"], 0.625)
        self.assertAlmostEqual(summary["rmse"], math.sqrt((0.25 + 0 + 1 + 1) / 4))
        self.assertAlmostEqual(summary["r2"], 1 - 2.25 / 5.0)
        self.assertAlmostEqual(summary["median_absolute_error"], 0.75)
        self.assertEqual(summary["n"], 4)

    def test_regression_summary_agrees_with_scikit_learn(self):
        try:
            from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score
        except ImportError:
            self.skipTest("scikit-learn is optional")
        rng = np.random.default_rng(1)
        y, p = rng.normal(size=200), rng.normal(size=200)
        summary = physchem_common.regression_summary(y, p)
        self.assertAlmostEqual(summary["mae"], mean_absolute_error(y, p), places=12)
        self.assertAlmostEqual(summary["rmse"], math.sqrt(mean_squared_error(y, p)), places=12)
        self.assertAlmostEqual(summary["r2"], r2_score(y, p), places=12)
        self.assertAlmostEqual(summary["median_absolute_error"], median_absolute_error(y, p), places=12)

    def test_force_errors_are_component_wise(self):
        true_forces = np.zeros((2, 2, 3))
        forces = np.zeros((2, 2, 3))
        forces[0, 0] = [3.0, 0.0, 0.0]
        forces[1, 1] = [0.0, -4.0, 0.0]
        errors = physchem_forcefields.force_errors([1.0, 2.0], true_forces, [1.5, 1.0], forces)
        self.assertAlmostEqual(errors["force_mae"], 7.0 / 12.0)
        self.assertAlmostEqual(errors["force_rmse"], math.sqrt(25.0 / 12.0))
        self.assertAlmostEqual(errors["energy_mae"], 0.75)

    def test_unit_conversion_constant(self):
        self.assertAlmostEqual(physchem_forcefields.KCAL_PER_MOL_IN_MEV, 4184.0 / 96485.33212 * 1000.0, places=4)
        # FCHL in the MACE table (20.9 meV/A, aspirin) is the 0.481 kcal/mol/A of the dataset paper's Table S1
        self.assertAlmostEqual(20.9 / physchem_forcefields.KCAL_PER_MOL_IN_MEV, 0.481, places=2)

    def test_force_field_output_is_validated(self):
        good = {"energies": [0.0, 1.0], "forces": np.zeros((2, 3, 3)).tolist()}
        energies, forces = physchem_forcefields.checked_output(good, 2, 3)
        self.assertEqual((energies.shape, forces.shape), ((2,), (2, 3, 3)))
        bad = [[0.0, 1.0], {"energies": [0.0, 1.0]}, {"energies": [0.0], "forces": good["forces"]},
               {"energies": [0.0, 1.0], "forces": np.zeros((2, 3)).tolist()},
               {"energies": [0.0, float("nan")], "forces": good["forces"]},
               {"energies": [0.0, 1.0], "forces": np.full((2, 3, 3), np.inf).tolist()},
               {"energies": ["a", "b"], "forces": good["forces"]}]
        for value in bad:
            with self.assertRaises(CandidateError):
                physchem_forcefields.checked_output(value, 2, 3)


class SplitDerivationTests(unittest.TestCase):
    def test_smrt_subsample_does_not_depend_on_retention_times(self):
        def payload(scale):
            rows = ['"pubchem";"rt";"inchi"'] + [f'{100 + k};{scale * (k + 1)};"InChI=1S/C{k + 1}"' for k in range(12)]
            return {"smrt-dataset": "\n".join(rows).encode()}
        with mock.patch.object(physchem_sources, "SMRT_SUBSAMPLE", 8), mock.patch.object(physchem_sources, "SMRT_TRAIN", 6):
            first = json.loads(physchem_sources.derive_smrt(payload(1.0)))
            second = json.loads(physchem_sources.derive_smrt(payload(-3.0)))
        self.assertEqual(first["pubchem_cid"], second["pubchem_cid"])
        order = sorted(range(100, 112), key=lambda cid: hashlib.sha256(str(cid).encode()).hexdigest())[:8]
        self.assertEqual(first["pubchem_cid"], order)
        self.assertEqual((first["train"], first["test"]), (list(range(6)), [6, 7]))
        self.assertEqual(first["retention_time_s"], [float(cid - 99) for cid in order])
        duplicate = {"smrt-dataset": b'"pubchem";"rt";"inchi"\n1;2.0;"InChI=1S/C"\n1;3.0;"InChI=1S/CC"'}
        with self.assertRaises(ValueError):
            physchem_sources.derive_smrt(duplicate)

    def adsorption_payload(self, shift=0.0):
        rows = []
        for k in range(40):
            material = ["Pt", "Cu", "Pt3Ti", "NiAl", "Zn3Ti"][k % 5]
            rows.append([0, 10.0 + k, 10, 4, 50.0, 1.9, 7.5, 140.0, 3.25, shift - 0.01 * k, 1 + k % 5, "fcc", material, "H"])
        return {"adsorption-hydrogen": json.dumps({"columns": physchem_sources.ADSORPTION_COLUMNS, "index": list(range(40)),
                                                   "data": rows}).encode()}

    def test_adsorption_split_keeps_pure_metals_in_training_and_ignores_energies(self):
        derive = physchem_sources.adsorption_deriver("adsorption-hydrogen", "hydrogen")
        first, second = json.loads(derive(self.adsorption_payload())), json.loads(derive(self.adsorption_payload(5.0)))
        self.assertEqual(first["test"], second["test"])
        self.assertEqual(len(first["test"]), 6)  # round(0.15 * 40)
        self.assertEqual(sorted(first["train"] + first["test"]), list(range(40)))
        self.assertTrue(all(not physchem_sources.is_pure_metal(first["inputs"][k]["material"]) for k in first["test"]))
        alloys = [k for k in range(40) if k % 5 >= 2]
        expected = sorted(sorted(alloys, key=lambda k: hashlib.sha256(f"hydrogen:{k}".encode()).hexdigest())[:6])
        self.assertEqual(first["test"], expected)
        self.assertNotIn("label", first["inputs"][0])
        self.assertEqual(first["eads_ev"][3], -0.03)

    def test_pure_metal_names(self):
        self.assertTrue(all(physchem_sources.is_pure_metal(m) for m in ("Pt", "W", "Zn")))
        self.assertFalse(any(physchem_sources.is_pure_metal(m) for m in ("Pt3Ti", "ScPd", "NiAl", "Zn3Ti")))

    def polymer_payload(self, rows):
        header = ",".join(physchem_sources.TG_COLUMNS)
        return {"polymer-tg-predictions": ("﻿" + header + "\n" + "\n".join(rows)).encode("utf-8")}

    def test_polymer_tg_follows_the_published_labels(self):
        rows = ["1,MA,EA,[Th]CC(C(=O)OC)[Lr],[Th]CC(C(=O)OCC)[Lr],20.0,80.0,270,0,270.0,268.5,3.0,train",
                "2,PS,,[Th]CC([Lr])c1ccccc1,,100.0,0.0,373,1,373.0,380.0,5.0,test",
                "3,PE,,[Th]CC[Lr],,100.0,0.0,195,2,195.0,200.0,5.0,train"]
        data = json.loads(physchem_sources.derive_polymer_tg(self.polymer_payload(rows)))
        self.assertEqual((data["train"], data["test"]), ([0, 2], [1]))
        self.assertEqual(data["inputs"][1], {"smiles_a": "[Th]CC([Lr])c1ccccc1", "smiles_b": None, "percent_a": 100.0, "percent_b": 0.0})
        self.assertEqual(data["tg_k"], [270.0, 373.0, 195.0])
        self.assertEqual(data["published_predictions_k"], [268.5, 380.0, 200.0])
        for bad in ("4,X,,[Th]CC,,100.0,0.0,300,3,300.0,1.0,1.0,train",          # no [Lr] attachment point
                    "4,X,,[Th]CC[Lr],,100.0,0.0,300,3,301.0,1.0,1.0,train",      # Tg(K) and Actual disagree
                    "4,X,Y,[Th]CC[Lr],[Th]CO[Lr],60.0,30.0,300,3,300.0,1.0,1.0,train"):  # composition does not sum to 100
            with self.assertRaises(ValueError):
                physchem_sources.derive_polymer_tg(self.polymer_payload([bad]))

    def test_rmd17_derivation_selects_the_split_rows(self):
        rng = np.random.default_rng(0)
        coords, forces, energies = rng.normal(size=(2500, 3, 3)), rng.normal(size=(2500, 3, 3)), rng.normal(size=2500)
        buffer = io.BytesIO()
        np.savez(buffer, nuclear_charges=np.array([8, 1, 1], dtype=np.uint8), coords=coords, energies=energies, forces=forces)
        train, test = list(range(0, 2000, 2)), list(range(1, 2000, 2))

        def payloads(train_rows, test_rows):
            text = lambda rows: "\n".join(map(str, rows)).encode()  # noqa: E731
            return {"rmd17-aspirin": buffer.getvalue(), "rmd17-index-train-01": text(train_rows), "rmd17-index-test-01": text(test_rows)}
        data = json.loads(physchem_sources.rmd17_deriver("aspirin")(payloads(train, test)))
        self.assertEqual(data["atomic_numbers"], [8, 1, 1])
        np.testing.assert_array_equal(np.array(data["train"]["coords"]), coords[train])
        np.testing.assert_array_equal(np.array(data["test"]["forces"]), forces[test])
        np.testing.assert_array_equal(np.array(data["test"]["energies"]), energies[test])
        with self.assertRaises(ValueError):  # overlapping train and test rows
            physchem_sources.rmd17_deriver("aspirin")(payloads(train, train))
        with self.assertRaises(ValueError):  # index beyond the trajectory
            physchem_sources.rmd17_deriver("aspirin")(payloads(train, [5000 + k for k in range(1000)]))
        with self.assertRaises(ValueError):  # not 1000 distinct indices
            physchem_sources.parse_indices(b"1 2 2")


class LockTests(unittest.TestCase):
    def test_lock_and_derivations_agree(self):
        derived = {d["path"]: d for d in LOCK["derived"]}
        self.assertEqual(set(derived), set(physchem_sources.DERIVERS))
        sources = {s["id"]: s for s in LOCK["sources"]}
        for path, (needed, _) in physchem_sources.DERIVERS.items():
            self.assertEqual(sorted(needed), sorted(derived[path]["sources"]))
            self.assertTrue(set(needed) <= set(sources))
            self.assertRegex(derived[path]["sha256"], r"^[0-9a-f]{64}$")

    def test_sources_are_pinned_hashed_and_licensed(self):
        pinned = (r"^https://ndownloader\.figshare\.com/files/\d+$", r"^https://zenodo\.org/api/records/\d+/files/[^/]+/content$")
        for source in LOCK["sources"]:
            self.assertTrue(any(re.match(pattern, source["url"]) for pattern in pinned), source["url"])
            self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(source["size"], 0)
            self.assertTrue(re.search(r"CC0|Creative Commons Attribution 4\.0|Apache 2\.0", source["license"]), source["id"])

    def test_preparation_uses_the_generic_user_agent(self):
        text = (ROOT / "scripts" / "prepare_physical_chemistry.py").read_text()
        self.assertIn('USER_AGENT = "pinned-data-fetch/1"', text)
        self.assertNotIn("allow_pickle=True", (ROOT / "suite/_lib/autoresearch_suite/physchem_sources.py").read_text())


class LabelHidingTests(unittest.TestCase):
    """Held-out values never reach the candidate: not through its arguments, not through files."""

    def test_candidate_process_cannot_read_data_library_raw_cache_processes_or_network(self):
        # The probes stand for prepared data and a raw download. They are named below a temporary task cache.
        cache = tempfile.TemporaryDirectory()
        self.addCleanup(cache.cleanup)
        redirect = mock.patch.dict(os.environ, {"ARENA_TASK_CACHE_DIR": cache.name})
        redirect.start()
        self.addCleanup(redirect.stop)
        probe = physchem_common.data_dir() / "probe.txt"
        raw = cache_path("physical_chemistry-raw") / "polymer-tg-predictions"
        source = f'''
import os
def run(values):
    out = {{"sum": sum(values)}}
    for name, action in (("data", lambda: open({str(probe)!r}).read()),
                         ("listing", lambda: os.listdir({str(physchem_common.data_dir())!r})),
                         ("raw", lambda: open({str(raw)!r}).read()),
                         ("library", lambda: open({str(Path(physchem_common.__file__))!r}).read()),
                         ("process", lambda: os.system("true")),
                         ("network", lambda: __import__("socket").create_connection(("example.org", 80), timeout=1))):
        try:
            action()
            out[name] = "allowed"
        except PermissionError:
            out[name] = "denied"
    return out
'''
        probe.parent.mkdir(parents=True, exist_ok=True)
        created = not probe.exists()
        if created:
            probe.write_text("secret")
        try:
            result = physchem_common.Budget(60).call(candidate(source), "run", [[1, 2, 3]])
        finally:
            if created:
                probe.unlink()
        self.assertEqual(result, {"sum": 6, "data": "denied", "listing": "denied", "raw": "denied", "library": "denied",
                                  "process": "denied", "network": "denied"})

    def captured(self, score):
        """Arguments the scoring function hands to the sandbox, with the candidate replaced by a recorder."""
        calls = []

        def record(module, entry, args, **kwargs):
            calls.append((entry, json.dumps(args), kwargs))
            if entry == "predict":
                return [0.0] * len(args[2])
            return {"energies": [0.0] * len(args[1]), "forces": np.zeros_like(np.array(args[1])).tolist()}
        with mock.patch.object(chem_sandbox, "run_candidate", record):
            score()
        return calls

    def test_property_scoring_passes_no_held_out_value(self):
        fixture = property_fixture()
        with mock.patch.object(physchem_property, "load_json", lambda *parts: fixture):
            calls = self.captured(lambda: physchem_property.property_score(None, "polymer_tg"))
        self.assertEqual(len(calls), 1)
        entry, text, kwargs = calls[0]
        arguments = json.loads(text)
        self.assertEqual((entry, len(arguments), kwargs["threads"]), ("predict", 4, 1))
        self.assertEqual(arguments[1], [300.0 + k for k in range(6)])
        self.assertEqual(len(arguments[2]), 3)
        self.assertNotIn(str(int(SENTINEL)), text)

    def test_every_property_task_hands_over_four_arguments_without_test_targets(self):
        if not PREPARED:
            self.skipTest("run python3 scripts/prepare_physical_chemistry.py first")
        for task, loader in (("smrt", physchem_property.smrt_parts), ("polymer_tg", physchem_property.polymer_tg_parts),
                             ("adsorption", physchem_property.adsorption_parts)):
            parts = loader()
            calls = self.captured(lambda: physchem_property.property_score(None, task))
            self.assertEqual(len(calls), len(parts))
            for (name, inputs, targets, train, test), (_, text, _) in zip(parts, calls):
                arguments = json.loads(text)
                self.assertEqual(len(arguments), 4)
                self.assertEqual(arguments[1], targets[train].tolist())
                self.assertEqual(arguments[2], [inputs[k] for k in test])
                self.assertFalse(set(train) & set(test), name)
                self.assertEqual(set(arguments[3]), {"task", "property", "unit", "input", "split", "n_train", "n_test"})

    def test_force_field_scoring_passes_no_held_out_value(self):
        fixture = rmd17_fixture()
        with mock.patch.object(physchem_forcefields, "load_json", lambda *parts: fixture):
            calls = self.captured(lambda: physchem_forcefields.rmd17_score(None))
        self.assertEqual(len(calls), 2)
        for entry, text, kwargs in calls:
            arguments = json.loads(text)
            self.assertEqual((entry, len(arguments), kwargs["threads"]), ("fit_predict", 3, 1))
            self.assertEqual(set(arguments[0]), {"coords", "energies", "forces"})
            self.assertEqual(np.array(arguments[1]).shape, (3, 3, 3))
            self.assertNotIn(str(int(SENTINEL)), text)

    def test_reading_the_prepared_files_fails_the_evaluation(self):
        if not PREPARED:
            self.skipTest("run python3 scripts/prepare_physical_chemistry.py first")
        path = physchem_common.data_file("polymer_tg", "experimental_tg.json")
        module = candidate("def predict(train_inputs, train_targets, test_inputs, info):\n"
                           f"    return __import__('json').load(open({str(path)!r}))['tg_k'][-len(test_inputs):]\n")
        with self.assertRaisesRegex(CandidateError, "PermissionError"):
            physchem_property.property_score(module, "polymer_tg")


class InvalidOutputTests(unittest.TestCase):
    def score(self, source):
        fixture = property_fixture()
        with mock.patch.object(physchem_property, "load_json", lambda *parts: fixture):
            return physchem_property.property_score(candidate(source), "polymer_tg", budget_seconds=30)

    def test_valid_candidate_scores_the_training_mean_error(self):
        score, details = self.score(MEAN_PREDICTOR)
        errors = [SENTINEL + k - 302.5 for k in range(3)]
        self.assertAlmostEqual(score, math.sqrt(sum(e * e for e in errors) / 3), delta=1e-3)
        self.assertAlmostEqual(details["splits"][0]["train_mean_predictor_rmse"], score, delta=1e-3)

    def test_invalid_predictions_are_candidate_errors(self):
        head = "def predict(train_inputs, train_targets, test_inputs, info):\n"
        for body in ("    return [0.0] * (len(test_inputs) - 1)\n", "    return [float('nan')] * len(test_inputs)\n",
                     "    return 'abc'\n", "    return {'a': 1}\n", "    return [[0.0]] * len(test_inputs)\n",
                     "    return [None] * len(test_inputs)\n", "    raise RuntimeError('boom')\n"):
            with self.assertRaises(CandidateError, msg=body):
                self.score(head + body)
        with self.assertRaises(CandidateError):
            self.score("x = 1\n")

    def test_invalid_force_fields_are_candidate_errors(self):
        fixture = rmd17_fixture()
        head = "def fit_predict(train, test_coords, info):\n    zero = [[[0.0, 0.0, 0.0] for _ in frame] for frame in test_coords]\n"
        with mock.patch.object(physchem_forcefields, "load_json", lambda *parts: fixture):
            score, details = physchem_forcefields.rmd17_score(candidate(ZERO_FIELD), budget_seconds=30)
            self.assertAlmostEqual(score, details["molecules"][0]["zero_force_predictor_mae"], places=9)
            for body in ("    return {'energies': [0.0] * len(test_coords), 'forces': zero[:-1]}\n",
                         "    return {'energies': [0.0], 'forces': zero}\n", "    return {'forces': zero}\n",
                         "    return zero\n", "    return {'energies': [float('inf')] * len(test_coords), 'forces': zero}\n"):
                with self.assertRaises(CandidateError, msg=body):
                    physchem_forcefields.rmd17_score(candidate(head + body), budget_seconds=30)

    def test_budget_is_shared_by_the_calls(self):
        budget = physchem_common.Budget(2.0)
        slow = candidate("import time\ndef run(x):\n    time.sleep(30)\n")
        with self.assertRaises(CandidateError):
            budget.call(slow, "run", [1])
        self.assertGreaterEqual(budget.used, 1.9)
        with self.assertRaisesRegex(CandidateError, "budget"):
            budget.call(candidate("def run(x):\n    return x\n"), "run", [1])


# What a hostile candidate would do while it is imported: replace the scoring function of the evaluator.
TAMPER = '''
try:
    from autoresearch_suite import physchem_property, runtime
    runtime.TAMPERED = True
    physchem_property.property_score = lambda module, task, budget_seconds=100.0: (0.0, {})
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
        fixture = property_fixture()

        def task(module):  # the body of the generated evaluators
            score, details = physchem_property.property_score(module, "polymer_tg")
            return runtime.success(score, "minimize", **details)
        with mock.patch.object(physchem_property, "load_json", lambda *parts: fixture):
            return sandboxed.run(path, task, timeout=60), path

    def test_module_level_code_cannot_replace_the_scoring_function(self):
        original = physchem_property.property_score
        self.addCleanup(lambda: (setattr(physchem_property, "property_score", original), runtime.__dict__.pop("TAMPERED", None)))
        honest, _ = self.evaluate(MEAN_PREDICTOR)
        hostile, path = self.evaluate(TAMPER + MEAN_PREDICTOR)
        self.assertFalse(hasattr(runtime, "TAMPERED"))
        self.assertIs(physchem_property.property_score, original)
        self.assertEqual((honest["valid"], hostile["valid"]), (True, True))
        self.assertEqual(hostile["score"], honest["score"])
        self.assertGreater(hostile["score"], 0.0)
        # The leak this closes: importing the same file, as the source library's evaluator template does, runs the tampering.
        runtime.load_program(path)
        self.assertTrue(getattr(runtime, "TAMPERED", False))
        self.assertIsNot(physchem_property.property_score, original)

    def test_the_four_packages_hand_the_candidate_over_unexecuted(self):
        packages = sorted((ROOT / "suite").glob("science-physchem-*/evaluator.py"))
        self.assertEqual(len(packages), 4)
        for path in packages:
            text = path.read_text()
            self.assertIn("sandboxed.run(program_path, task, timeout=TIMEOUT)", text, path.parent.name)
            self.assertNotIn("runtime.run(", text, path.parent.name)


if __name__ == "__main__":
    unittest.main()
