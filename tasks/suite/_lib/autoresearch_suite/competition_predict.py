"""Scoring of the two prediction competitions: SAMPL log P challenges and the M4 forecasting competition.

The candidate is called in a child process (chem_sandbox) that receives the
public inputs only (the evaluators load it with sandboxed.run, so none of its
statements runs in the evaluator's process): the SMILES of the challenge molecules, or the training
part of every series and the horizon. The experimental values and the test
part of the series stay in the evaluator process and are read from files
pinned by SHA-256 (competition_data).

Metrics follow the organisers' code:

* SAMPL: root-mean-square error over the challenge molecules, as in
  logP_analysis.py of the SAMPL6 and SAMPL7 repositories;
* M4: sMAPE and MASE averaged over all forecasts of all series and the
  overall weighted average OWA relative to Naive2, as in "Benchmarks and
  Evaluation.R" of the M4-methods repository. The weekly series have
  frequency 1 in the competition, so the MASE scale is the mean absolute
  first difference of the training part and Naive2 is the last observation.
"""
from __future__ import annotations

import math

import numpy as np

from . import chem_sandbox
from .competition_data import load_json
from .runtime import require

FORECAST_LIMIT = 1e12


def real_vector(values, count, name):
    require(isinstance(values, (list, tuple)), f"{name} must be a list")
    require(len(values) == count, f"{name} must have {count} entries, found {len(values)}")
    out = []
    for value in values:
        require(isinstance(value, (int, float)) and not isinstance(value, bool), f"{name} must contain numbers")
        require(math.isfinite(value), f"{name} must contain finite numbers")
        out.append(float(value))
    return out


def run_sandboxed(module, entry, args, timeout):
    """One candidate call in the child process: single thread, no access to the data directory or the repository."""
    return chem_sandbox.run_candidate(module, entry, args, wall_seconds=timeout, threads=1, memory_mb=3072)


# --- SAMPL log P -----------------------------------------------------------------

def rmse(predicted, measured):
    if len(predicted) != len(measured) or not measured:
        raise ValueError("predictions and measurements must be equally many and not empty")
    return math.sqrt(sum((p - m) ** 2 for p, m in zip(predicted, measured)) / len(measured))


def sampl_logp(module, data_name, sha256, timeout=60):
    """RMSE of predict(smiles) against the measured octanol-water log P values."""
    data = load_json(data_name, sha256)
    smiles, measured = list(data["smiles"]), [float(v) for v in data["logp"]]
    result = run_sandboxed(module, "predict", [smiles], timeout)
    predicted = real_vector(result, len(smiles), "predict(smiles)")
    require(all(abs(v) <= 100 for v in predicted), "log P predictions must lie in [-100, 100]")
    value = rmse(predicted, measured)
    errors = [p - m for p, m in zip(predicted, measured)]
    return value, {"rmse": value, "mae": sum(abs(e) for e in errors) / len(errors), "mean_error": sum(errors) / len(errors),
                   "molecules": len(smiles), "verification": "held_out_measurements"}


# --- M4 forecasting ----------------------------------------------------------------

def m4_errors(train, test, forecasts, frequency=1):
    """(sMAPE, MASE) of the M4 evaluation: means over every forecast of every series."""
    smape_sum = mase_sum = 0.0
    count = 0
    for history, actual, forecast in zip(train, test, forecasts):
        history = np.asarray(history, dtype=np.float64)
        actual = np.asarray(actual, dtype=np.float64)
        forecast = np.asarray(forecast, dtype=np.float64)
        if len(history) <= frequency or len(forecast) != len(actual):
            raise ValueError("a series is too short or the forecast has the wrong length")
        scale = np.abs(history[frequency:] - history[:-frequency]).mean()
        if scale <= 0:
            raise ValueError("a training series is constant; MASE is undefined")
        gap = np.abs(actual - forecast)
        denominator = np.abs(actual) + np.abs(forecast)
        # A term with zero actual and zero forecast is 0/0 in the official code; every M4 value is positive
        # (checked when the data are prepared), so the denominator cannot vanish.
        if (denominator <= 0).any():
            raise ValueError("sMAPE is undefined for a zero actual value with a zero forecast")
        smape_sum += float((200.0 * gap / denominator).sum())
        mase_sum += float((gap / scale).sum())
        count += len(actual)
    return smape_sum / count, mase_sum / count


def naive_forecasts(train, horizon):
    """Naive2 for non-seasonal data (frequency 1): the last observation, repeated."""
    return [[float(history[-1])] * horizon for history in train]


def owa(train, test, forecasts, frequency=1):
    horizon = len(test[0])
    smape, mase = m4_errors(train, test, forecasts, frequency)
    base_smape, base_mase = m4_errors(train, test, naive_forecasts(train, horizon), frequency)
    value = 0.5 * (smape / base_smape + mase / base_mase)
    return value, {"owa": value, "smape": smape, "mase": mase, "naive2_smape": base_smape, "naive2_mase": base_mase}


def m4_forecast(module, data_name, sha256, timeout=60):
    """OWA of forecast(series, horizon) on one frequency of the M4 data set (frequency-1 series only)."""
    data = load_json(data_name, sha256)
    require_frequency_one(data)
    train, test, horizon = data["train"], data["test"], int(data["horizon"])
    result = run_sandboxed(module, "forecast", [train, horizon], timeout)
    require(isinstance(result, (list, tuple)) and len(result) == len(train),
            f"forecast(series, horizon) must return {len(train)} forecasts, one per series")
    forecasts = [real_vector(row, horizon, f"forecast of series {index}") for index, row in enumerate(result)]
    require(all(abs(v) <= FORECAST_LIMIT for row in forecasts for v in row),
            f"forecasts must not exceed {FORECAST_LIMIT:g} in absolute value")
    value, details = owa(train, test, forecasts, 1)
    return value, {**details, "series": len(train), "horizon": horizon, "verification": "held_out_test_values"}


def require_frequency_one(data):
    if int(data.get("frequency", 0)) != 1:
        raise ValueError("this scorer implements Naive2 and the MASE scale for frequency-1 M4 data only")
