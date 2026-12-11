"""Property prediction on three literature datasets with fixed, documented held-out sets.

smrt          reversed-phase retention time (s) of a fixed 10,000-molecule subsample of the METLIN SMRT set
              (Domingo-Almenara et al. 2019); 7,500 training and 2,500 test molecules; score = test MAE.
polymer_tg    experimental glass-transition temperature (K) of 315 homopolymers and 351 binary copolymers
              (Bhati et al. 2026) with the authors' train/test labels (599/67); score = test RMSE.
adsorption    DFT adsorption energies (eV) of H and of O/OH on pure metals and binary intermetallics
              (Martinez-Alonso et al. 2024); 85/15 split per table with pure metals in training;
              score = mean of the two test MAEs.

Every held-out set is predicted by ``predict(train_inputs, train_targets, test_inputs, info)`` in a fresh child
process (physchem_common.Budget) that receives no held-out values.
"""
from __future__ import annotations

import numpy as np

from .physchem_common import Budget, load_json, predictions, regression_summary

BUDGET_SECONDS = 100.0


def smrt_parts():
    data = load_json("smrt", "retention_time_subsample.json")
    return [("subsample", data["inchi"], np.asarray(data["retention_time_s"], dtype=float), data["train"], data["test"])]


def polymer_tg_parts():
    data = load_json("polymer_tg", "experimental_tg.json")
    return [("authors_split", data["inputs"], np.asarray(data["tg_k"], dtype=float), data["train"], data["test"])]


def adsorption_parts():
    parts = []
    for name in ("hydrogen", "oxygen_hydroxyl"):
        data = load_json("adsorption", f"{name}.json")
        parts.append((name, data["inputs"], np.asarray(data["eads_ev"], dtype=float), data["train"], data["test"]))
    return parts


TASKS = {
    "smrt": {"parts": smrt_parts, "metric": "mae", "unit": "s", "property": "reversed-phase retention time",
             "input": "InChI"},
    "polymer_tg": {"parts": polymer_tg_parts, "metric": "rmse", "unit": "K", "property": "glass-transition temperature",
                   "input": "repeat units with composition"},
    "adsorption": {"parts": adsorption_parts, "metric": "mae", "unit": "eV", "property": "DFT adsorption energy",
                   "input": "site and composition descriptors"},
}
RETAINED_SECONDS = 300.0  # molecules eluting earlier are the non-retained group of the SMRT paper's Fig. 1b


def property_score(module, task, budget_seconds=BUDGET_SECONDS):
    """(score, details): mean over the task's held-out sets of its metric; lower is better."""
    if task not in TASKS:
        raise ValueError(f"unknown property task {task}")
    spec = TASKS[task]
    budget = Budget(budget_seconds)
    rows = []
    for name, inputs, targets, train, test in spec["parts"]():
        info = {"task": task, "property": spec["property"], "unit": spec["unit"], "input": spec["input"], "split": name,
                "n_train": len(train), "n_test": len(test)}
        raw = budget.call(module, "predict", [[inputs[k] for k in train], targets[train].tolist(),
                                              [inputs[k] for k in test], info])
        predicted = predictions(raw, len(test))
        row = {"split": name, **regression_summary(targets[test], predicted)}
        row["train_mean_predictor_" + spec["metric"]] = regression_summary(
            targets[test], np.full(len(test), float(np.mean(targets[train]))))[spec["metric"]]
        if task == "smrt":
            retained = targets[test] >= RETAINED_SECONDS
            row["retained_mae"] = float(np.mean(np.abs(targets[test][retained] - predicted[retained])))
            row["retained_n"] = int(retained.sum())
        rows.append(row)
    scores = [row[spec["metric"]] for row in rows]
    details = {"task": task, "metric": spec["metric"], "unit": spec["unit"], "splits": rows,
               "mean_" + spec["metric"]: float(np.mean(scores)), "candidate_seconds": round(budget.used, 3)}
    for key in ("mae", "rmse", "r2"):
        details.setdefault("mean_" + key, float(np.mean([row[key] for row in rows])))
    return float(np.mean(scores)), details


def published_polymer_tg_errors():
    """Errors of the predictions published with the dataset, on the authors' test rows (reference check)."""
    data = load_json("polymer_tg", "experimental_tg.json")
    truth = np.asarray(data["tg_k"], dtype=float)[data["test"]]
    return regression_summary(truth, np.asarray(data["published_predictions_k"], dtype=float)[data["test"]])


__all__ = ["TASKS", "property_score", "published_polymer_tg_errors"]
