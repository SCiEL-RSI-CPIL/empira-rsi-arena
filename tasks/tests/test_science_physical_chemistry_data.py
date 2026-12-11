"""Physical chemistry collection: catalog records, prepared data and seed runs.

Tests that need the prepared data (python3 scripts/prepare_physical_chemistry.py, written to the task cache) are
skipped when it is absent. The fixture tests of the collection are in test_science_physical_chemistry.py.
"""
import hashlib
import json
import math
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
from autoresearch_suite import physchem_common, physchem_forcefields, physchem_property, physchem_sources  # noqa: E402
from suite_test_support import needs, registered, source_candidate as candidate  # noqa: E402

LOCK = json.loads((ROOT / "catalog" / "physical_chemistry-data-lock.json").read_text())
RECORDS = json.loads((ROOT / "catalog" / "science" / "physical_chemistry.json").read_text())
RECEIPT = ROOT / "validation" / "physical-chemistry-checks.json"
PREPARED = all((physchem_common.data_dir() / d["path"]).is_file() for d in LOCK["derived"])
# The source's tests read contracts, protocols and limits from its generator module (physchem_specs), which is
# not part of this library; the same values are read from the generated packages, keyed by the family each states.
PACKAGES = registered("physical_chemistry")


MEAN_PREDICTOR = ("def predict(train_inputs, train_targets, test_inputs, info):\n"
                  "    return [sum(train_targets) / len(train_targets)] * len(test_inputs)\n")


class CatalogTests(unittest.TestCase):
    def test_every_task_records_a_sourced_reference_value(self):
        self.assertEqual(len(RECORDS), 4)
        protocols = {name: spec["protocol"] for name, spec in PACKAGES.items()}
        for record in RECORDS:
            sota = record["state_of_the_art"]
            self.assertEqual(sota["kind"], "published_value", record["id"])
            self.assertTrue(isinstance(sota["value"], float) and math.isfinite(sota["value"]))
            self.assertIsInstance(sota["protocol_identical"], bool)
            self.assertTrue(sota["statement"] and sota["unit"] and sota["as_of"])
            self.assertTrue(sota["sources"] and all(s["url"].startswith("https://") and s["locator"] for s in sota["sources"]))
            self.assertTrue(sota["references"] and all(r["locator"] and isinstance(r["protocol_identical"], bool) for r in sota["references"]))
            self.assertIn(sota["value"], [r["value"] for r in sota["references"]])
            verified = protocols[record["family"]] == "recreated_verified"
            # labels.reference = published_value is reserved for evaluators with a recorded reference check
            self.assertEqual(record["labels"]["reference"], "published_value" if verified else "none", record["id"])
            self.assertTrue(sota["protocol_identical"] <= verified, record["id"])
            self.assertTrue(record["id"].startswith("science-physchem-"))
            self.assertTrue(all(r.startswith("file:data/physical_chemistry/") for r in record["requires"]))

    def test_reference_values_are_not_shown_to_the_search_system(self):
        contracts = {name: spec["contract"] for name, spec in PACKAGES.items()}
        for record in RECORDS:
            shown = [record["name"], record["description"], contracts[record["family"]]]
            config = ROOT / "suite" / record["id"] / "config.yaml"
            if config.is_file():
                shown.append(config.read_text())
                shown.append((ROOT / "suite" / record["id"] / "initial_program.py").read_text())
            sota = record["state_of_the_art"]
            values = {sota["value"]} | {r["value"] for r in sota["references"]}
            for value in values:
                token = re.compile(r"(?<![\d.])" + re.escape(f"{value:g}") + r"(?![\d])")
                for text in shown:
                    self.assertIsNone(token.search(text), f"{record['id']}: reference value {value:g} is visible to the candidate")

    def test_families_have_one_thread_and_the_harness_time_limit(self):
        self.assertEqual(len(PACKAGES), 4)
        for spec in PACKAGES.values():
            self.assertEqual(spec["timeout"], 120)
            self.assertEqual(spec["direction"], "minimize")
            self.assertIn("one thread", spec["contract"])
            self.assertIn("within 100 s", spec["contract"])
        self.assertEqual((physchem_common.THREADS, physchem_property.BUDGET_SECONDS, physchem_forcefields.BUDGET_SECONDS), (1, 100.0, 100.0))


@unittest.skipUnless(PREPARED, "run python3 scripts/prepare_physical_chemistry.py first")
class PreparedDataTests(unittest.TestCase):
    def test_prepared_files_match_the_lock(self):
        for entry in LOCK["derived"]:
            data = (physchem_common.data_dir() / entry["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"], entry["path"])

    def test_smrt_subsample(self):
        data = physchem_common.load_json("smrt", "retention_time_subsample.json")
        self.assertEqual((data["source_records"], len(data["inchi"]), len(data["train"]), len(data["test"])), (80038, 10000, 7500, 2500))
        self.assertEqual(len(set(data["pubchem_cid"])), 10000)
        keys = [hashlib.sha256(str(cid).encode()).hexdigest() for cid in data["pubchem_cid"]]
        self.assertEqual(keys, sorted(keys))
        times = np.array(data["retention_time_s"])
        self.assertTrue(0.02 < np.mean(times[data["test"]] < physchem_property.RETAINED_SECONDS) < 0.04)

    @needs("rdkit")
    def test_polymer_split_holds_out_repeat_unit_combinations(self):
        from rdkit import Chem
        data = physchem_common.load_json("polymer_tg", "experimental_tg.json")
        self.assertEqual((len(data["inputs"]), len(data["train"]), len(data["test"])), (666, 599, 67))

        def system(k):
            record = data["inputs"][k]
            return tuple(sorted(Chem.MolToSmiles(Chem.MolFromSmiles(s)) for s in (record["smiles_a"], record["smiles_b"]) if s))
        self.assertFalse({system(k) for k in data["train"]} & {system(k) for k in data["test"]})
        self.assertEqual(sum(data["inputs"][k]["smiles_b"] is None for k in data["test"]), 32)

    def test_published_polymer_predictions_reproduce_the_published_errors(self):
        errors = physchem_property.published_polymer_tg_errors()
        self.assertEqual((round(errors["rmse"], 2), round(errors["mae"], 2), round(errors["r2"], 3),
                          round(errors["median_absolute_error"], 2), errors["n"]), (14.26, 9.07, 0.982, 5.08, 67))
        record = next(r for r in RECORDS if r["id"] == "science-physchem-polymer-glass-transition")
        self.assertEqual(record["state_of_the_art"]["value"], round(errors["rmse"], 2))

    def test_adsorption_tables(self):
        sizes = {"hydrogen": (921, 783, 138), "oxygen_hydroxyl": (1699, 1444, 255)}
        for table, expected in sizes.items():
            data = physchem_common.load_json("adsorption", f"{table}.json")
            self.assertEqual((len(data["inputs"]), len(data["train"]), len(data["test"])), expected)
            self.assertFalse(set(data["train"]) & set(data["test"]))
            self.assertFalse(any(physchem_sources.is_pure_metal(data["inputs"][k]["material"]) for k in data["test"]))
            trained = {data["inputs"][k]["material"] for k in data["train"]}
            self.assertTrue({data["inputs"][k]["material"] for k in data["test"]} <= trained)

    def test_rmd17_split(self):
        for molecule, atoms in (("aspirin", 21), ("ethanol", 9)):
            data = physchem_common.load_json("rmd17", f"{molecule}.json")
            self.assertEqual(len(data["atomic_numbers"]), atoms)
            self.assertEqual(np.array(data["train"]["forces"]).shape, (1000, atoms, 3))
            self.assertEqual(np.array(data["test"]["coords"]).shape, (1000, atoms, 3))
            self.assertFalse(set(data["train_indices"]) & set(data["test_indices"]))
            net_force = np.abs(np.array(data["test"]["forces"]).sum(axis=1)).max()
            self.assertLess(net_force, 0.05)  # forces of an isolated molecule sum to zero (kcal/mol/Angstrom)

    def test_training_mean_candidate_scores_the_reported_baseline(self):
        score, details = physchem_property.property_score(candidate(MEAN_PREDICTOR), "polymer_tg", budget_seconds=60)
        self.assertAlmostEqual(score, details["splits"][0]["train_mean_predictor_rmse"], places=9)
        self.assertEqual(details["splits"][0]["n"], 67)


@unittest.skipUnless(PREPARED and (ROOT / "suite" / RECORDS[0]["id"] / "evaluator.py").is_file(),
                     "prepare the data and build the packages first")
class SeedRunTests(unittest.TestCase):
    """Each generated evaluator scores its seed on the prepared source data within the time limit."""

    def run_seed(self, slug, upper):
        task_id = "science-physchem-" + slug
        directory = ROOT / "suite" / task_id
        done = subprocess.run([sys.executable, str(directory / "evaluator.py"), str(directory / "initial_program.py")],
                              capture_output=True, text=True, timeout=110, cwd=ROOT)
        result = json.loads(done.stdout.strip().splitlines()[-1])
        self.assertEqual((done.returncode, result["valid"], result["error"]), (0, True, None), result)
        self.assertEqual(result["combined_score"], -result["score"])
        self.assertLess(result["score"], upper)
        self.assertLess(result["elapsed_seconds"], 60.0)
        if RECEIPT.is_file():
            recorded = json.loads(RECEIPT.read_text())["tasks"].get(task_id, {}).get("seed_score")
            if recorded is not None:
                self.assertAlmostEqual(result["score"], recorded, delta=1e-6 * abs(recorded))
        return result

    def test_rmd17_seed(self):
        result = self.run_seed("rmd17-force-fields", 10.0)
        self.assertTrue(all(row["force_mae"] < row["zero_force_predictor_mae"] / 3 for row in result["molecules"]))

    def test_polymer_seed(self):
        result = self.run_seed("polymer-glass-transition", 60.0)
        self.assertLess(result["mean_rmse"], result["splits"][0]["train_mean_predictor_rmse"] / 2)

    def test_adsorption_seed(self):
        result = self.run_seed("intermetallic-adsorption-energy", 0.6)
        self.assertEqual([row["split"] for row in result["splits"]], ["hydrogen", "oxygen_hydroxyl"])

    def test_smrt_seed(self):
        result = self.run_seed("smrt-retention-time", 150.0)
        self.assertLess(result["mean_mae"], result["splits"][0]["train_mean_predictor_mae"])

    def test_module_level_tampering_gains_nothing_in_the_package_evaluator(self):
        """The package evaluator hands the file over unexecuted: replacing the scorer at import time changes nothing."""
        directory = ROOT / "suite" / "science-physchem-polymer-glass-transition"
        tamper = ("try:\n    from autoresearch_suite import physchem_property\n"
                  "    physchem_property.property_score = lambda module, task, budget_seconds=100.0: (0.0, {})\n"
                  "except Exception:\n    pass\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "candidate.py"
            path.write_text(tamper + MEAN_PREDICTOR)
            done = subprocess.run([sys.executable, str(directory / "evaluator.py"), str(path)], capture_output=True, text=True,
                                  timeout=110, cwd=ROOT)
        result = json.loads(done.stdout.strip().splitlines()[-1])
        self.assertIs(result["valid"], True)
        self.assertAlmostEqual(result["score"], result["splits"][0]["train_mean_predictor_rmse"], places=9)
        self.assertGreater(result["score"], 1.0)


if __name__ == "__main__":
    unittest.main()
