"""Molecular property prediction on three datasets from the primary chemistry literature, cross-validated.

``freesolv``     experimental hydration free energies of 642 small neutral molecules (Mobley and Guthrie 2014;
                 FreeSolv 0.52, kcal/mol); score: RMSE.
``esol``         measured aqueous solubilities of 1128 compounds (Delaney 2004; log10 mol/L); score: RMSE.
``photoswitch``  experimental pi-pi* transition wavelengths of the E isomers of 392 azo photoswitches
                 (Griffiths et al. 2022; nm); score: MAE, the article's metric.

None of the sources defines a split, so each dataset has a fixed five-fold assignment made at preparation
(chemlit_sources.fold_assignment; rows that are the same molecule share a fold). The candidate's
``predict(train_molecules, train_values, test_molecules, info)`` is called once per fold in a fresh sandboxed
process that receives the other four folds with their values and the held-out fold without values. The score is
the error of the pooled out-of-fold predictions over all molecules, so every molecule is predicted exactly once by
a model that never saw its value.

Each file also carries estimates that need no training data: FreeSolv's alchemical free-energy calculations, the
ESOL equation's values, TD-DFT wavelengths for a subset of the photoswitches. ``reference_scores`` scores them
with the task's own metric on the same molecules; they are never passed to a candidate.
"""
from __future__ import annotations

import numpy as np

from .chemlit_common import cross_validated, error_metrics, fold_indices, load

PER_CALL_SECONDS = 40
DATASETS = {
    "freesolv": {"metric": "rmse", "references": ("gaff_alchemical_calculation",)},
    "esol": {"metric": "rmse", "references": ("esol_equation",)},
    "photoswitch": {"metric": "mae", "references": ("cam_b3lyp", "pbe0")},
}


def public_inputs(data):
    """What a candidate may see of each molecule: its SMILES and its name (empty when the source gives none)."""
    return [{"smiles": item["smiles"], "name": item["name"]} for item in data["items"]]


def reference_subsets(data, names):
    """Indices of the molecules for which each stored reference estimate exists."""
    return {name: [i for i, value in enumerate(data["reference"][name]) if value is not None] for name in names}


def property_score(module, dataset, budget=None):
    """Error of the pooled out-of-fold predictions (lower is better) and the details reported with it."""
    if dataset not in DATASETS:
        raise ValueError(f"unknown dataset {dataset}")
    metric = DATASETS[dataset]["metric"]
    data = load(dataset)
    values = np.asarray(data["values"], float)
    info = {"dataset": dataset, "property": data["property"], "unit": data["unit"], "metric": metric}
    predicted, baseline = cross_validated(module, "predict", public_inputs(data), values, data["folds"], data["n_folds"], info,
                                          PER_CALL_SECONDS, budget)
    overall = error_metrics(values, predicted)
    folds = [{"fold": k, "n": len(test), metric: error_metrics(values[test], predicted[test])[metric]}
             for k, (_, test) in enumerate(fold_indices(data["folds"], data["n_folds"]))]
    details = {**overall, "metric": metric, "unit": data["unit"], "dataset": dataset, "n_folds": data["n_folds"], "folds": folds,
               f"train_mean_predictor_{metric}": error_metrics(values, baseline)[metric]}
    if dataset == "photoswitch":  # the molecules that also have a TD-DFT wavelength in the source file
        details["subsets"] = {name: {"n": len(rows), "mae": error_metrics(values[rows], predicted[rows])["mae"]}
                              for name, rows in reference_subsets(data, DATASETS[dataset]["references"]).items()}
    return overall[metric], details


def reference_scores(dataset):
    """The source file's own training-free estimates scored against the measured values (evaluator side only)."""
    data = load(dataset)
    values = np.asarray(data["values"], float)
    scores = {}
    for name, rows in reference_subsets(data, DATASETS[dataset]["references"]).items():
        estimate = np.array([data["reference"][name][i] for i in rows], float)
        scores[name] = error_metrics(values[rows], estimate)
    return scores
