"""Reactivity prediction on two reaction datasets from the primary chemistry literature.

Barrier heights (Grambow, Pattanaik and Green 2020): 11961 gas-phase elementary reactions of molecules with up to
seven heavy atoms (C, H, N, O), each an atom-mapped reactant and product SMILES with explicit hydrogens and the
wB97X-D3/def2-TZVP activation energy (kcal/mol). The source defines no split. The fixed five-fold assignment made
at preparation keeps all reactions of one reactant in one fold, and a reaction together with its exact reverse, so
a held-out reaction never shares its reactant with a training reaction. ``predict(train_reactions, train_values,
test_reactions, info)`` is called once per fold in a fresh sandboxed process; the score is the mean absolute error
of the pooled out-of-fold predictions.

Deoxyfluorination yields (Nielsen, Ahneman, Riera and Doyle 2018): the 640 screening reactions (32 alcohols x 4
bases x 5 sulfonyl fluorides) are the training set and the 100 reactions of the five validation alcohols 1ag-1ak,
which the article held out, are the test set. One call; the score is the root-mean-square error of the predicted
yields (percent) over the 100 test reactions, and the error for each alcohol is reported, as in the article.
"""
from __future__ import annotations

import numpy as np

from .chem_common import predictions
from .chemlit_common import TimeBudget, call, cross_validated, error_metrics, fold_indices, load

BARRIER_SECONDS_PER_CALL = 40
DEOXYFLUORINATION_SECONDS = 90
REACTION_FIELDS = ("alcohol", "base", "sulfonyl_fluoride", "alcohol_smiles", "base_smiles", "sulfonyl_fluoride_smiles")


def barrier_inputs(data):
    """What a candidate may see of each reaction: the atom-mapped reactant and product SMILES."""
    return [{"reactant": item["reactant"], "product": item["product"]} for item in data["items"]]


def barrier_score(module, budget=None):
    """Mean absolute error (kcal/mol) of the pooled out-of-fold activation energies; lower is better."""
    data = load("barriers")
    values = np.asarray(data["values"], float)
    info = {"dataset": "barriers", "property": data["property"], "unit": data["unit"], "metric": "mae"}
    predicted, baseline = cross_validated(module, "predict", barrier_inputs(data), values, data["folds"], data["n_folds"], info,
                                          BARRIER_SECONDS_PER_CALL, budget)
    overall = error_metrics(values, predicted)
    folds = [{"fold": k, "n": len(test), "mae": error_metrics(values[test], predicted[test])["mae"]}
             for k, (_, test) in enumerate(fold_indices(data["folds"], data["n_folds"]))]
    return overall["mae"], {**overall, "metric": "mae", "unit": data["unit"], "dataset": "barriers", "n_folds": data["n_folds"],
                            "folds": folds, "train_mean_predictor_mae": error_metrics(values, baseline)["mae"]}


def deoxyfluorination_inputs(data):
    """What a candidate may see of each reaction: component names, SMILES and the article's descriptors."""
    return [{**{field: item[field] for field in REACTION_FIELDS}, "descriptors": dict(item["descriptors"])} for item in data["items"]]


def deoxyfluorination_score(module, budget=None):
    """RMSE (percent yield) on the 100 reactions of the five held-out alcohols; lower is better."""
    data = load("deoxyfluorination")
    inputs = deoxyfluorination_inputs(data)
    values = np.asarray(data["values"], float)
    train = [i for i, part in enumerate(data["split"]) if part == "train"]
    test = [i for i, part in enumerate(data["split"]) if part == "test"]
    info = {"dataset": "deoxyfluorination", "property": data["property"], "unit": data["unit"], "metric": "rmse",
            "n_train": len(train), "n_test": len(test), "descriptor_names": list(data["descriptor_names"])}
    raw = call(module, "predict", [[inputs[i] for i in train], values[train].tolist(), [inputs[i] for i in test], info],
               budget or TimeBudget(), DEOXYFLUORINATION_SECONDS)
    predicted = predictions(raw, len(test))
    truth = values[test]
    overall = error_metrics(truth, predicted)
    alcohols = [data["items"][i]["alcohol"] for i in test]
    per_alcohol = []
    for name in sorted(set(alcohols), key=alcohols.index):
        rows = [k for k, alcohol in enumerate(alcohols) if alcohol == name]
        per_alcohol.append({"alcohol": name, "n": len(rows), "rmse": error_metrics(truth[rows], predicted[rows])["rmse"]})
    baseline = np.full(len(test), float(np.mean(values[train])))
    return overall["rmse"], {**overall, "metric": "rmse", "unit": data["unit"], "dataset": "deoxyfluorination",
                             "n_train": len(train), "alcohols": per_alcohol,
                             "train_mean_predictor_rmse": error_metrics(truth, baseline)["rmse"]}
