"""Chemistry-literature collection: catalog records, prepared data and seed runs.

Tests that need the prepared data (python3 scripts/prepare_chemistry_literature.py, written to the task cache)
are skipped when it is absent. The seed runs of the three slower tasks (about 75 s together on one thread) run
only with ARENA_SLOW_TESTS=1, so that the file stays short on machines with a process-time limit. The fixture
tests of the collection are in test_science_chemistry_literature.py.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))
sys.path.insert(0, str(ROOT / "tests"))
from autoresearch_suite import chemlit_common, chemlit_property, chemlit_reactions, chemlit_sources  # noqa: E402
from autoresearch_suite.runtime import CandidateError  # noqa: E402
from suite_test_support import SLOW, load, registered, source_candidate as candidate  # noqa: E402

try:
    import rdkit  # noqa: F401
    HAVE_RDKIT = True
except ImportError:
    HAVE_RDKIT = False

LOCK = json.loads((ROOT / "catalog" / "chemistry_literature-data-lock.json").read_text())
DEFINITIONS = json.loads((ROOT / "catalog" / "science" / "chemistry_literature.json").read_text())
RECEIPT = ROOT / "validation" / "chemistry-literature-checks.json"
PREPARED = all((chemlit_common.data_dir() / entry["path"]).is_file() for entry in LOCK["derived"])
# The source's tests read contracts, protocols and notes from its generator module (chemlit_specs), which is not
# part of this library; the same values are read from the generated packages, keyed by the family each states.
PACKAGES = registered("chemistry_literature")


MEAN = "def predict(train_inputs, train_values, test_inputs, info):\n    return [sum(train_values) / len(train_values)] * len(test_inputs)\n"


class CatalogTests(unittest.TestCase):
    def test_references_are_sourced_and_kept_out_of_the_text_given_to_the_search(self):
        contracts = {name: spec["contract"] for name, spec in PACKAGES.items()}
        self.assertEqual(len(DEFINITIONS), 5)
        for record in DEFINITIONS:
            state = record["state_of_the_art"]
            self.assertIn(state["kind"], {"published_value", "none"})
            self.assertEqual(state["value"] is None, state["kind"] == "none")
            self.assertTrue(state["references"])
            shown = [record["name"], record["description"], contracts[record["family"]]]
            config = ROOT / "suite" / record["id"] / "config.yaml"
            if config.is_file():
                shown.append(config.read_text())
            for reference in state["references"]:
                self.assertTrue(reference["source_url"].startswith("https://"))
                self.assertTrue(reference["locator"].strip())
                self.assertIsInstance(reference["protocol_identical"], bool)
                self.assertIn(reference["origin"], {"published", "recomputed_from_source_data", "recomputed_with_published_method"})
                if reference["value"] is not None:
                    pattern = r"(?<![\d.])" + re.escape(str(reference["value"])) + r"(?!\d)"
                    for text in shown:
                        self.assertIsNone(re.search(pattern, text), (record["id"], reference["value"]))
            self.assertTrue(all(s["url"].startswith("https://") and s["locator"] for s in record["sources"]))
            self.assertTrue(record["limitations"])

    def test_reference_label_follows_the_recorded_reference_check(self):
        """labels.reference = published_value is reserved for evaluators with a recorded reference check
        (protocol recreated_verified, tests/test_suite.py); the comparison values of the other tasks stay in
        state_of_the_art."""
        protocols = {name: spec["protocol"] for name, spec in PACKAGES.items()}
        for record in DEFINITIONS:
            verified = protocols[record["family"]] == "recreated_verified"
            state = record["state_of_the_art"]
            self.assertEqual(record["labels"]["reference"], "published_value" if verified else "none", record["id"])
            if verified:  # the recorded value is a protocol-identical reference of this evaluator
                self.assertEqual(state["kind"], "published_value", record["id"])
                self.assertTrue(any(r["value"] == state["value"] and r["protocol_identical"] for r in state["references"]), record["id"])
            if "protocol_identical" in state:  # a value marked protocol-identical needs the reference check
                self.assertTrue(state["protocol_identical"] <= verified, record["id"])
            manifest = ROOT / "suite" / record["id"] / "task.json"
            if manifest.is_file():
                generated = json.loads(manifest.read_text())
                self.assertEqual(generated["labels"]["reference"], record["labels"]["reference"], record["id"])
                self.assertEqual(generated["execution"]["suite"]["protocol"], protocols[record["family"]], record["id"])
        self.assertEqual([r["id"] for r in DEFINITIONS if r["labels"]["reference"] == "published_value"],
                         ["science-chemlit-freesolv-hydration-free-energy"])

    def test_photoswitch_reference_is_a_published_value_of_another_protocol(self):
        """The 13.3 nm of the dataset's authors is the mean over the article's 20 random 80/20 splits
        (train_test_split(X, y, test_size=0.2, random_state=i), i = 0..19, in property_prediction/predict_with_GPR.py
        of the pinned repository), not an error on this task's five folds grouped by molecule."""
        task_id = "science-chemlit-photoswitch-transition-wavelength"
        record = next(r for r in DEFINITIONS if r["id"] == task_id)
        state = record["state_of_the_art"]
        self.assertEqual((state["kind"], state["value"]), ("published_value", 13.3))  # the number and its kind are kept
        self.assertIs(state["protocol_identical"], False)
        self.assertEqual(record["labels"]["reference"], "none")  # published_value needs a recorded reference check
        published = next(r for r in state["references"] if r["value"] == state["value"])
        self.assertEqual((published["origin"], published["protocol_identical"]), ("published", False))
        pin = "The-Photoswitch-Dataset/tree/e30d68287d7803bc0199604e2693ef50b5ee6b3b"
        self.assertIn(pin, published["source_url"])
        self.assertTrue(any(pin in source["url"] for source in state["sources"]))
        self.assertIn("predict_with_GPR.py", published["locator"])
        for text in (state["statement"], record["limitations"][0]):
            self.assertIn("20 random 80/20", text)
            self.assertIn("test_size=0.2, random_state=i", text)
            self.assertIn("not protocol-identical", text)
        self.assertFalse(any("partitions are not published" in text for text in [state["statement"], published["note"], *record["limitations"]]))
        notes = " ".join(load(f"suite/{task_id}/problem.json")["notes"])
        self.assertIn("not protocol-identical", notes)
        directory = ROOT / "suite" / task_id
        if (directory / "problem.json").is_file():  # the generated package states the same
            for name in ("problem.json", "task.json"):
                generated = json.loads((directory / name).read_text())
                self.assertEqual(generated["state_of_the_art"], state, name)
                self.assertEqual(generated["labels"]["reference"], "none", name)
            readme = (directory / "README.txt").read_text()
            self.assertIn("Published value, not protocol-identical", readme)
            self.assertIn("reference `none`", readme)
            self.assertNotIn("reference `published_value`", readme)

    def test_every_source_states_a_licence_and_is_pinned(self):
        for source in LOCK["sources"]:
            self.assertRegex(source["license"], r"CC BY 4\.0|MIT License")
            self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(source["size"], 0)
            self.assertTrue(source.get("repository_commit") in source["url"] if "repository_commit" in source else "zenodo.org/api/records/" in source["url"])
        self.assertEqual({entry["path"] for entry in LOCK["derived"]}, set(chemlit_sources.DERIVERS))


@unittest.skipUnless(PREPARED and HAVE_RDKIT, "run python3 scripts/prepare_chemistry_literature.py first")
class PreparedDataTests(unittest.TestCase):
    def test_prepared_files_match_the_lock(self):
        for entry in LOCK["derived"]:
            data = (chemlit_common.data_dir() / entry["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"], entry["path"])

    def test_sizes_and_folds(self):
        for name, n in (("freesolv", 642), ("esol", 1128), ("photoswitch", 392), ("barriers", 11961)):
            data = chemlit_common.load(name)
            self.assertEqual((len(data["items"]), len(data["values"]), len(data["folds"])), (n, n, n))
            parts = chemlit_common.fold_indices(data["folds"], data["n_folds"])
            self.assertEqual(sorted(i for _, test in parts for i in test), list(range(n)))
            self.assertTrue(all(np.isfinite(data["values"])))

    def test_no_molecule_is_in_two_folds(self):
        from rdkit import Chem
        for name in ("freesolv", "esol", "photoswitch"):
            data = chemlit_common.load(name)
            folds = {}
            for item, fold in zip(data["items"], data["folds"]):
                folds.setdefault(Chem.MolToSmiles(Chem.MolFromSmiles(item["smiles"])), set()).add(fold)
            self.assertTrue(all(len(f) == 1 for f in folds.values()), name)

    def test_held_out_reactants_never_occur_in_training_and_reverse_pairs_stay_together(self):
        from rdkit import Chem
        data = chemlit_common.load("barriers")
        cache = {}

        def identity(text):
            if text not in cache:
                molecule = Chem.MolFromSmiles(text)
                for atom in molecule.GetAtoms():
                    atom.SetAtomMapNum(0)
                cache[text] = Chem.MolToSmiles(molecule)
            return cache[text]
        reactant_folds, pair_fold = {}, {}
        for item, fold in zip(data["items"], data["folds"]):
            reactant, product = identity(item["reactant"]), identity(item["product"])
            reactant_folds.setdefault(reactant, set()).add(fold)
            pair_fold[(reactant, product)] = fold
        self.assertEqual(len(reactant_folds), 1156)
        self.assertTrue(all(len(f) == 1 for f in reactant_folds.values()))
        reverse = [(pair, fold) for pair, fold in pair_fold.items() if pair[::-1] in pair_fold]
        self.assertEqual(len(reverse), 116)
        self.assertTrue(all(pair_fold[pair[::-1]] == fold for pair, fold in reverse))

    def test_deoxyfluorination_holds_out_the_five_validation_alcohols(self):
        data = chemlit_common.load("deoxyfluorination")
        train = {item["alcohol"] for item, part in zip(data["items"], data["split"]) if part == "train"}
        test = {item["alcohol"] for item, part in zip(data["items"], data["split"]) if part == "test"}
        self.assertEqual((data["split"].count("train"), data["split"].count("test")), (640, 100))
        self.assertEqual((len(train), sorted(test)), (32, ["1ag", "1ah", "1ai", "1aj", "1ak"]))
        self.assertFalse(train & test)
        self.assertFalse({item["alcohol_smiles"] for item, part in zip(data["items"], data["split"]) if part == "train"}
                         & {item["alcohol_smiles"] for item, part in zip(data["items"], data["split"]) if part == "test"})
        self.assertEqual(len(data["descriptor_names"]), 23)

    def test_reference_values_recomputed_from_the_source_files(self):
        freesolv = chemlit_property.reference_scores("freesolv")["gaff_alchemical_calculation"]
        self.assertEqual(freesolv["n"], 642)
        self.assertAlmostEqual(freesolv["rmse"], 1.5416, places=4)
        # Duarte Ramos Matos et al. (2017): RMS error 6.4, average absolute error 4.7, average error 1.3 kJ/mol
        self.assertEqual([round(freesolv[key] * 4.184, 1) for key in ("rmse", "mae", "mean_signed_error")], [6.4, 4.7, 1.3])
        esol = chemlit_property.reference_scores("esol")["esol_equation"]
        self.assertEqual(esol["n"], 1128)
        self.assertAlmostEqual(esol["rmse"], 0.9101, places=4)
        tddft = chemlit_property.reference_scores("photoswitch")
        self.assertEqual((tddft["cam_b3lyp"]["n"], tddft["pbe0"]["n"]), (117, 114))
        self.assertAlmostEqual(tddft["cam_b3lyp"]["mae"], 18.95, places=2)
        self.assertAlmostEqual(tddft["pbe0"]["mae"], 26.64, places=2)
        for record in DEFINITIONS:  # the recorded recomputed values are these values
            for reference in record["state_of_the_art"]["references"]:
                if reference["origin"] == "recomputed_from_source_data":
                    recomputed = {1.5416: freesolv["rmse"], 0.9101: esol["rmse"], 18.95: tddft["cam_b3lyp"]["mae"], 26.64: tddft["pbe0"]["mae"]}
                    self.assertAlmostEqual(recomputed[reference["value"]], reference["value"], places=2)

    def test_training_mean_candidate_scores_the_reported_baseline(self):
        score, details = chemlit_property.property_score(candidate(MEAN), "freesolv")
        self.assertAlmostEqual(score, details["train_mean_predictor_rmse"], places=12)
        self.assertEqual(details["n"], 642)
        score, details = chemlit_reactions.deoxyfluorination_score(candidate(MEAN))
        self.assertAlmostEqual(score, details["train_mean_predictor_rmse"], places=12)
        self.assertEqual([row["n"] for row in details["alcohols"]], [20] * 5)

    def test_candidate_that_opens_the_prepared_file_is_rejected(self):
        path = chemlit_common.data_file("freesolv.json")
        peek = candidate("import json\ndef predict(train_inputs, train_values, test_inputs, info):\n"
                         f"    data = json.load(open({str(path)!r}))\n"
                         "    stored = dict(zip((item['smiles'] for item in data['items']), data['values']))\n"
                         "    return [stored[m['smiles']] for m in test_inputs]\n")
        with self.assertRaises(CandidateError) as caught:
            chemlit_property.property_score(peek, "freesolv")
        self.assertIn("denied", str(caught.exception))

    def test_wrong_length_is_rejected_on_the_real_tasks(self):
        short = candidate("def predict(train_inputs, train_values, test_inputs, info):\n    return [0.0] * (len(test_inputs) - 1)\n")
        for score in (lambda: chemlit_property.property_score(short, "photoswitch"), lambda: chemlit_reactions.deoxyfluorination_score(short)):
            with self.assertRaises(CandidateError):
                score()


def seed_run(task_id):
    directory = ROOT / "suite" / task_id
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    process = subprocess.run([sys.executable, str(directory / "evaluator.py"), str(directory / "initial_program.py")], cwd=ROOT,
                             capture_output=True, text=True, timeout=110, env=env)
    return json.loads(process.stdout.strip().splitlines()[-1]), process.returncode


@unittest.skipUnless(PREPARED and HAVE_RDKIT, "run python3 scripts/prepare_chemistry_literature.py first")
class SeedRunTests(unittest.TestCase):
    """The generated seed of every task runs through its generated evaluator: valid, finite, under 60 s."""

    def check(self, task_id):
        if not (ROOT / "suite" / task_id / "evaluator.py").is_file():
            self.skipTest("the package is not in this library")
        result, code = seed_run(task_id)
        self.assertEqual(code, 0)
        self.assertIs(result["valid"], True)
        self.assertIsNone(result["error"])
        self.assertEqual(result["direction"], "minimize")
        self.assertTrue(math.isfinite(result["score"]))
        self.assertEqual(result["combined_score"], -result["score"])
        self.assertLess(result["elapsed_seconds"], 60.0)
        if RECEIPT.is_file():  # the recorded evidence is the score of this seed
            recorded = json.loads(RECEIPT.read_text())["tasks"].get(task_id)
            if recorded:
                self.assertAlmostEqual(result["score"], recorded["seed_score"], places=6)

    def slow(self, task_id):
        if not SLOW:
            self.skipTest("set ARENA_SLOW_TESTS=1 to run the three slower seeds (about 75 s together)")
        self.check(task_id)

    def test_deoxyfluorination_seed(self):
        self.check("science-chemlit-deoxyfluorination-yield-new-alcohols")

    def test_photoswitch_seed(self):
        self.check("science-chemlit-photoswitch-transition-wavelength")

    def test_freesolv_seed(self):
        self.slow("science-chemlit-freesolv-hydration-free-energy")

    def test_esol_seed(self):
        self.slow("science-chemlit-esol-aqueous-solubility")

    def test_barrier_seed(self):
        self.slow("science-chemlit-reaction-barrier-heights")

    def test_module_level_tampering_gains_nothing_in_the_package_evaluator(self):
        """The package evaluator hands the file over unexecuted: replacing the scorer at import time changes nothing."""
        task_id = "science-chemlit-deoxyfluorination-yield-new-alcohols"
        tamper = ("try:\n    from autoresearch_suite import chemlit_reactions\n"
                  "    chemlit_reactions.deoxyfluorination_score = lambda module, budget=None: (0.0, {})\n"
                  "except Exception:\n    pass\n")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.py"
            path.write_text(tamper + MEAN)
            process = subprocess.run([sys.executable, str(ROOT / "suite" / task_id / "evaluator.py"), str(path)], cwd=ROOT,
                                     capture_output=True, text=True, timeout=110)
        result = json.loads(process.stdout.strip().splitlines()[-1])
        self.assertIs(result["valid"], True)
        self.assertAlmostEqual(result["score"], result["train_mean_predictor_rmse"], places=12)
        self.assertGreater(result["score"], 1.0)


if __name__ == "__main__":
    unittest.main()
