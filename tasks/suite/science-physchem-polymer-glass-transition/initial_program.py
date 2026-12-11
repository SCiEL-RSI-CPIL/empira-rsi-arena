"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np


def featurize(polymers):
    """Composition-weighted 1024-bin Morgan count fingerprints (radius 2) of the repeat units.

    The attachment points [Th] and [Lr] are kept as atoms, so the fingerprints see where the chain continues.
    """
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
    cache = {}

    def counts(smiles):
        if smiles not in cache:
            mol = Chem.MolFromSmiles(smiles)
            cache[smiles] = np.zeros(1024) if mol is None else generator.GetCountFingerprintAsNumPy(mol).astype(float)
        return cache[smiles]
    rows = []
    for polymer in polymers:
        row = polymer["percent_a"] / 100.0 * counts(polymer["smiles_a"])
        if polymer["smiles_b"]:
            row = row + polymer["percent_b"] / 100.0 * counts(polymer["smiles_b"])
        rows.append(row)
    return np.array(rows)


def predict(train_inputs, train_targets, test_inputs, info):
    """Random forest on composition-weighted fingerprints (simple baseline); temperatures in K."""
    from sklearn.ensemble import RandomForestRegressor
    model = RandomForestRegressor(n_estimators=100, n_jobs=1, random_state=0)
    model.fit(featurize(train_inputs), np.asarray(train_targets, dtype=float))
    return model.predict(featurize(test_inputs)).tolist()
# EVOLVE-BLOCK-END
