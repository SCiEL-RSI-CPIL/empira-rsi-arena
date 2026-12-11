"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np


def featurize(molecules):
    """Counts of Morgan substructures (radius 2) folded to 1024 positions."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
    return np.array([generator.GetCountFingerprintAsNumPy(Chem.MolFromSmiles(m["smiles"])).astype(float) for m in molecules])


def predict(train_molecules, train_values, test_molecules, info):
    """Random forest on substructure counts (simple baseline); one value per test molecule, in the unit of the training values."""
    from sklearn.ensemble import RandomForestRegressor
    model = RandomForestRegressor(n_estimators=100, n_jobs=1, random_state=0)
    model.fit(featurize(train_molecules), np.asarray(train_values, dtype=float))
    return model.predict(featurize(test_molecules)).tolist()
# EVOLVE-BLOCK-END
