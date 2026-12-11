"""Shared helpers of the chemistry-literature collection (chemlit_*.py).

Prepared data live in ``data/chemistry_literature`` of the task cache
(arena_task_paths: ARENA_TASK_CACHE_DIR, default ~/.cache/empira/tasks), outside the task library (written by
``scripts/prepare_chemistry_literature.py`` and verified against
``catalog/chemistry_literature-data-lock.json``). Evaluators never use the
network.

Every candidate call runs in ``chem_sandbox`` (the child process of the
chemistry research collection): the child receives the training inputs with
their values and the held-out inputs without values, and nothing else; the
prepared data directory and this package are hidden from it. Here the sandbox
is used with one thread and a wall-clock budget that all calls of one
evaluation share, so that a whole evaluation stays below the suite's time
limit on a shared machine.
"""
from __future__ import annotations

import json
import time

import numpy as np

from arena_task_paths import data_root
from . import chem_sandbox
from .chem_common import mae, pearson, predictions, r2, rmse, spearman
from .runtime import CandidateError

THREADS = 1
MEMORY_MB = 3072
TOTAL_WALL_SECONDS = 100.0  # all candidate calls of one evaluation together
PREPARE = "python3 scripts/prepare_chemistry_literature.py"


def data_dir():
    return data_root() / "chemistry_literature"


def data_file(name):
    """Path of one prepared file; a clear error when the data were not prepared."""
    path = data_dir() / name
    if not path.is_file():
        raise FileNotFoundError(f"missing prepared data file {path}; run {PREPARE}")
    return path


def load(name):
    """A prepared dataset (``freesolv``, ``esol``, ``photoswitch``, ``barriers``, ``deoxyfluorination``)."""
    return json.loads(data_file(f"{name}.json").read_text(encoding="utf-8"))


class TimeBudget:
    """Wall-clock seconds shared by the candidate calls of one evaluation."""

    def __init__(self, total=TOTAL_WALL_SECONDS, clock=time.monotonic):
        self.total = float(total)
        self.clock = clock
        self.started = clock()

    def remaining(self):
        return self.total - (self.clock() - self.started)

    def limit(self, per_call):
        """Seconds the next call may use; a candidate that used up the budget is invalid."""
        left = self.remaining()
        if left < 1.0:
            raise CandidateError(f"the candidate used the whole time budget of {self.total:.0f} s before all calls were made")
        return min(float(per_call), left)


def call(module, entry, arguments, budget, per_call):
    """One sandboxed candidate call: single thread, shared time budget, held-out values never passed."""
    return chem_sandbox.run_candidate(module, entry, arguments, wall_seconds=budget.limit(per_call), threads=THREADS,
                                      memory_mb=MEMORY_MB)


def error_metrics(truth, predicted):
    """Errors of predictions against the held-out values."""
    truth, predicted = np.asarray(truth, float), np.asarray(predicted, float)
    return {"rmse": rmse(truth, predicted), "mae": mae(truth, predicted), "r2": r2(truth, predicted),
            "pearson_r": pearson(truth, predicted), "spearman_rho": spearman(truth, predicted),
            "mean_signed_error": float(np.mean(predicted - truth)), "n": int(len(truth))}


def fold_indices(folds, n_folds):
    """(train, test) index lists of every fold; the test parts partition the items."""
    folds = list(folds)
    if sorted(set(folds)) != list(range(n_folds)):
        raise ValueError("fold labels must be 0..n_folds-1 and every fold must be used")
    return [([i for i, f in enumerate(folds) if f != k], [i for i, f in enumerate(folds) if f == k]) for k in range(n_folds)]


def cross_validated(module, entry, inputs, values, folds, n_folds, info, per_call, budget=None):
    """Out-of-fold predictions of ``entry`` for every item, and the out-of-fold predictions of the training mean.

    For each fold the candidate is called in a fresh process with the other
    folds' inputs and values and this fold's inputs; ``info`` is passed with
    the fold number and the sizes added.
    """
    budget = budget or TimeBudget()
    values = np.asarray(values, float)
    predicted = np.full(len(values), np.nan)
    baseline = np.full(len(values), np.nan)
    for k, (train, test) in enumerate(fold_indices(folds, n_folds)):
        details = {**info, "fold": k, "n_folds": n_folds, "n_train": len(train), "n_test": len(test)}
        raw = call(module, entry, [[inputs[i] for i in train], values[train].tolist(), [inputs[i] for i in test], details],
                   budget, per_call)
        predicted[test] = predictions(raw, len(test), name=f"predictions of fold {k}")
        baseline[test] = float(np.mean(values[train]))
    return predicted, baseline


__all__ = ["CandidateError", "TimeBudget", "call", "cross_validated", "data_dir", "data_file", "error_metrics",
           "fold_indices", "load", "mae", "predictions", "rmse"]
