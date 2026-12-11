"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

COLUMNS = ["season", "holiday", "workingday", "weather", "temp", "atemp", "humidity", "windspeed"]


def features(table):
    stamp = pd.to_datetime(table["datetime"])
    calendar = np.column_stack([stamp.dt.hour, stamp.dt.dayofweek, stamp.dt.month, stamp.dt.year - 2011])
    return np.column_stack([calendar, table[COLUMNS].to_numpy(dtype=float)])


def fit_predict(train, test_inputs, time_budget_s):
    """Gradient-boosted trees on calendar and weather columns, fitted to log(count + 1)."""
    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0)
    model.fit(features(train), np.log1p(train["count"].to_numpy(dtype=float)))
    return np.clip(np.expm1(model.predict(features(test_inputs))), 0.0, None)
# EVOLVE-BLOCK-END
