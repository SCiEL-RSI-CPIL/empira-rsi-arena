"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
from sklearn.ensemble import ExtraTreesClassifier


def fit_predict(train, test_inputs, time_budget_s):
    """Extremely randomised trees on the 54 cartographic columns."""
    model = ExtraTreesClassifier(n_estimators=60, random_state=0, n_jobs=1)
    model.fit(train["features"], train["labels"])
    return model.predict(test_inputs["features"])
# EVOLVE-BLOCK-END
