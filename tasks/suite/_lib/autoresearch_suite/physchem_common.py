"""Shared helpers of the physical chemistry and catalysis collection (physchem_*.py).

Prepared files are written by ``scripts/prepare_physical_chemistry.py`` into
``data/physical_chemistry`` of the task cache (arena_task_paths: ARENA_TASK_CACHE_DIR, default ~/.cache/empira/tasks),
outside the task library, and verified against
``catalog/physical_chemistry-data-lock.json``. Evaluators never use the network.

Every scoring call of a candidate goes through ``Budget.call``, which runs the
candidate's entry point in the child process of ``chem_sandbox`` (one thread,
no network, no subprocesses, no read access to the prepared data or to this
library). The child receives only the arguments listed in the task contract:
training inputs with their values and held-out inputs without values. The
held-out values stay in the evaluator process and are compared here.
"""
from __future__ import annotations

import json
import time

import numpy as np

from arena_task_paths import data_root
from . import chem_sandbox
from .chem_common import mae, predictions, r2, rmse
from .runtime import CandidateError

THREADS = 1
MEMORY_MB = 4096


def data_dir():
    return data_root() / "physical_chemistry"


def data_file(*parts):
    """Path of one prepared file; a clear error when the data were not prepared."""
    path = data_dir().joinpath(*parts)
    if not path.is_file():
        raise FileNotFoundError(f"missing prepared data file {path}; run python3 scripts/prepare_physical_chemistry.py")
    return path


def load_json(*parts):
    return json.loads(data_file(*parts).read_text(encoding="utf-8"))


class Budget:
    """Wall-clock budget shared by all candidate calls of one evaluation.

    Each call may use what is left of the budget; a call that exceeds it, or a
    call made after the budget is spent, is a candidate failure.
    """

    def __init__(self, seconds):
        self.seconds = float(seconds)
        self.used = 0.0
        self.calls = 0

    @property
    def remaining(self):
        return self.seconds - self.used

    def call(self, module, entry, args):
        if self.remaining <= 0.5:
            raise CandidateError(f"candidate used the whole {self.seconds:.0f} s budget before call {self.calls + 1}")
        started = time.monotonic()
        try:
            return chem_sandbox.run_candidate(module, entry, args, wall_seconds=self.remaining, threads=THREADS,
                                              memory_mb=MEMORY_MB)
        finally:
            self.used += time.monotonic() - started
            self.calls += 1


def median_absolute_error(y, p):
    return float(np.median(np.abs(np.asarray(y, float) - np.asarray(p, float))))


def regression_summary(y, p):
    """Errors of one held-out set in the target's unit."""
    return {"mae": mae(y, p), "rmse": rmse(y, p), "r2": r2(y, p), "median_absolute_error": median_absolute_error(y, p),
            "n": int(len(y))}


__all__ = ["Budget", "data_dir", "data_file", "load_json", "mae", "median_absolute_error", "predictions", "r2",
           "regression_summary", "rmse", "CandidateError"]
