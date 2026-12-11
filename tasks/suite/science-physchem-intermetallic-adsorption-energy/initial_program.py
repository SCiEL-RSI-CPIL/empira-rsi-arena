"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np

NUMERIC = ("biaxial_strain_percent", "psi", "outer_electrons_a", "outer_electrons_b", "unit_cell_volume", "wen", "wie",
           "war", "gcn")


def featurize(records):
    """The nine numeric descriptors plus a flag that separates OH from O and H."""
    return np.array([[float(r[key]) for key in NUMERIC] + [1.0 if r["adsorbate"] == "OH" else 0.0] for r in records])


def predict(train_inputs, train_targets, test_inputs, info):
    """Random forest on the tabulated descriptors (simple baseline); adsorption energies in eV."""
    from sklearn.ensemble import RandomForestRegressor
    model = RandomForestRegressor(n_estimators=100, n_jobs=1, random_state=0)
    model.fit(featurize(train_inputs), np.asarray(train_targets, dtype=float))
    return model.predict(featurize(test_inputs)).tolist()
# EVOLVE-BLOCK-END
