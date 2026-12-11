"""Molecular force fields on the revised MD17 set (Christensen and von Lilienfeld 2020).

For aspirin and ethanol the candidate's ``fit_predict(train, test_coords, info)`` receives the 1,000 training
configurations of the authors' first split (coordinates, total energies and forces computed with PBE/def2-SVP)
and the coordinates of the 1,000 test configurations, and returns energies and forces for the test
configurations. Each molecule is handled in a fresh child process (physchem_common.Budget) that receives no test
energies or forces. Units are those of the source: Angstrom, kcal/mol and kcal/mol/Angstrom.

The score is the mean over the two molecules of the mean absolute error of the force components, the quantity
tabulated for this dataset in the literature (often in meV/Angstrom; 1 kcal/mol = 43.3641 meV). Energy errors are
reported, not scored.
"""
from __future__ import annotations

import numpy as np

from .physchem_common import Budget, CandidateError, load_json

MOLECULES = ("aspirin", "ethanol")
BUDGET_SECONDS = 100.0
KCAL_PER_MOL_IN_MEV = 43.3641  # 1 kcal/mol = 4184 J/mol / (96485.332 J/mol per eV) = 43.3641 meV


def checked_output(value, n_test, n_atoms):
    """Validate the candidate's result: finite energies (n_test,) and forces (n_test, n_atoms, 3)."""
    if not isinstance(value, dict) or "energies" not in value or "forces" not in value:
        raise CandidateError("fit_predict must return {'energies': [...], 'forces': [...]}")
    try:
        energies = np.asarray(value["energies"], dtype=float)
        forces = np.asarray(value["forces"], dtype=float)
    except (TypeError, ValueError):
        raise CandidateError("energies and forces must be numeric arrays") from None
    if energies.shape != (n_test,):
        raise CandidateError(f"energies must have shape ({n_test},), got {energies.shape}")
    if forces.shape != (n_test, n_atoms, 3):
        raise CandidateError(f"forces must have shape ({n_test}, {n_atoms}, 3), got {forces.shape}")
    if not (np.all(np.isfinite(energies)) and np.all(np.isfinite(forces))):
        raise CandidateError("energies or forces contain NaN or infinite values")
    return energies, forces


def force_errors(true_energies, true_forces, energies, forces):
    """Component-wise force MAE and RMSE, and energy MAE, of one molecule."""
    difference = np.asarray(forces, float) - np.asarray(true_forces, float)
    return {"force_mae": float(np.mean(np.abs(difference))), "force_rmse": float(np.sqrt(np.mean(difference ** 2))),
            "energy_mae": float(np.mean(np.abs(np.asarray(energies, float) - np.asarray(true_energies, float))))}


def rmd17_score(module, budget_seconds=BUDGET_SECONDS):
    """(score, details): mean force MAE (kcal/mol/Angstrom) over aspirin and ethanol; lower is better."""
    budget = Budget(budget_seconds)
    rows = []
    for molecule in MOLECULES:
        data = load_json("rmd17", f"{molecule}.json")
        train, test = data["train"], data["test"]
        n_test, n_atoms = len(test["energies"]), len(data["atomic_numbers"])
        info = {"molecule": molecule, "atomic_numbers": data["atomic_numbers"], "n_train": len(train["energies"]),
                "n_test": n_test, "units": data["units"], "level_of_theory": "PBE/def2-SVP"}
        raw = budget.call(module, "fit_predict", [train, test["coords"], info])
        energies, forces = checked_output(raw, n_test, n_atoms)
        row = {"molecule": molecule, "n_atoms": n_atoms, "n_train": info["n_train"], "n_test": n_test,
               **force_errors(test["energies"], test["forces"], energies, forces)}
        row["force_mae_mev_per_angstrom"] = row["force_mae"] * KCAL_PER_MOL_IN_MEV
        row["energy_mae_mev"] = row["energy_mae"] * KCAL_PER_MOL_IN_MEV
        row["zero_force_predictor_mae"] = float(np.mean(np.abs(np.asarray(test["forces"], float))))
        rows.append(row)
    score = float(np.mean([row["force_mae"] for row in rows]))
    return score, {"metric": "mean force MAE", "unit": "kcal/mol/angstrom", "molecules": rows, "mean_force_mae": score,
                   "mean_energy_mae": float(np.mean([row["energy_mae"] for row in rows])),
                   "candidate_seconds": round(budget.used, 3)}


__all__ = ["MOLECULES", "checked_output", "force_errors", "rmd17_score"]
