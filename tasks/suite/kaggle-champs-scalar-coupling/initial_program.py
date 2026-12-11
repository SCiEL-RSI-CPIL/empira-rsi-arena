"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np

BINS = 200


def distances(table):
    """Distance in Angstrom between the two coupled atoms of every row."""
    start = table["molecule_atom_start"][table["molecule"]]
    a = table["atom_xyz"][start + table["atom_index_0"]]
    b = table["atom_xyz"][start + table["atom_index_1"]]
    return np.linalg.norm(a - b, axis=1)


def fit_predict(train, test_inputs, time_budget_s):
    """Per coupling type: mean training coupling constant in quantile bins of the interatomic distance."""
    r_train, r_test = distances(train), distances(test_inputs)
    target = train["scalar_coupling_constant"]
    out = np.zeros(len(r_test))
    for code in np.unique(test_inputs["type"]):
        rows, test_rows = train["type"] == code, test_inputs["type"] == code
        edges = np.quantile(r_train[rows], np.linspace(0.0, 1.0, BINS + 1)[1:-1])
        bins = np.searchsorted(edges, r_train[rows])
        sums = np.bincount(bins, weights=target[rows], minlength=BINS)
        counts = np.bincount(bins, minlength=BINS)
        table = np.where(counts > 0, sums / np.maximum(counts, 1), target[rows].mean())
        out[test_rows] = table[np.searchsorted(edges, r_test[test_rows])]
    return out
# EVOLVE-BLOCK-END
