"""Reference candidate for the deoxyfluorination task: the approach of Nielsen et al. (2018) re-run with scikit-learn.

A random forest on the article's 23 computed and categorical descriptors, trained on the 640 screening reactions.
500 trees and a third of the descriptors per split are the regression defaults of the R package randomForest; the
article says only that R was used, and the authors' settings and predictions are not published, so this is this
library's re-run of the approach, not the authors' model.
"""
import numpy as np


def predict(train_reactions, train_yields, test_reactions, info):
    from sklearn.ensemble import RandomForestRegressor
    names = info["descriptor_names"]
    train = np.array([[reaction["descriptors"][name] for name in names] for reaction in train_reactions])
    test = np.array([[reaction["descriptors"][name] for name in names] for reaction in test_reactions])
    model = RandomForestRegressor(n_estimators=500, max_features=1.0 / 3.0, n_jobs=1, random_state=0)
    model.fit(train, np.asarray(train_yields, dtype=float))
    return model.predict(test).tolist()
