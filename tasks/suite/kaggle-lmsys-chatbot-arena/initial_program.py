"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import json

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

CLASSES = ["winner_model_a", "winner_model_b", "winner_tie"]


def turns(cell):
    """A prompt or response cell is a JSON list with one string (or null) per conversation turn."""
    try:
        return [turn or "" for turn in json.loads(cell)]
    except (TypeError, ValueError):
        return [str(cell)]


def features(table):
    rows = []
    for prompt, a, b in zip(table["prompt"], table["response_a"], table["response_b"]):
        prompt, a, b = turns(prompt), " ".join(turns(a)), " ".join(turns(b))
        length_a, length_b = np.log1p(len(a)), np.log1p(len(b))
        words_a, words_b = np.log1p(len(a.split())), np.log1p(len(b.split()))
        rows.append([length_a, length_b, length_a - length_b, abs(length_a - length_b), words_a - words_b,
                     a.count("\n") - b.count("\n"), float(a == b), float(not a.strip()), float(not b.strip()),
                     np.log1p(len(" ".join(prompt))), float(len(prompt))])
    return np.array(rows, dtype=float)


def fit_predict(train, test_inputs, time_budget_s):
    """Multinomial logistic regression on the lengths of the two responses and of the prompt."""
    scaler = StandardScaler()
    x_train = scaler.fit_transform(features(train))
    labels = train[CLASSES].to_numpy().argmax(axis=1)
    model = LogisticRegression(C=1.0, max_iter=500)
    model.fit(x_train, labels)
    return model.predict_proba(scaler.transform(features(test_inputs)))
# EVOLVE-BLOCK-END
