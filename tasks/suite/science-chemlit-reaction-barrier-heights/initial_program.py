"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np


def featurize(reactions):
    """Product minus reactant counts of Morgan substructures (radius 2, folded to 2048 positions)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    cache = {}

    def counts(smiles):
        if smiles not in cache:
            cache[smiles] = generator.GetCountFingerprintAsNumPy(Chem.MolFromSmiles(smiles)).astype(np.float32)
        return cache[smiles]
    return np.array([counts(r["product"]) - counts(r["reactant"]) for r in reactions])


def predict(train_reactions, train_values, test_reactions, info):
    """Random forest on difference fingerprints (simple baseline); activation energies in kcal/mol."""
    from sklearn.ensemble import RandomForestRegressor
    model = RandomForestRegressor(n_estimators=20, max_features="sqrt", n_jobs=1, random_state=0)
    model.fit(featurize(train_reactions), np.asarray(train_values, dtype=float))
    return model.predict(featurize(test_reactions)).tolist()
# EVOLVE-BLOCK-END
