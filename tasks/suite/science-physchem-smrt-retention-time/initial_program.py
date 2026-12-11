"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np


def featurize(inchis):
    """2048-bin Morgan count fingerprints (radius 2); molecules RDKit cannot read become zero vectors."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    rows = np.zeros((len(inchis), 2048), dtype=np.float32)
    for k, inchi in enumerate(inchis):
        mol = Chem.MolFromInchi(inchi)
        if mol is not None:
            rows[k] = generator.GetCountFingerprintAsNumPy(mol)
    return rows


def predict(train_inputs, train_targets, test_inputs, info):
    """Ridge regression on fingerprint counts (simple baseline); retention times in seconds."""
    from sklearn.linear_model import Ridge
    model = Ridge(alpha=1.0)
    model.fit(featurize(train_inputs), np.asarray(train_targets, dtype=float))
    return model.predict(featurize(test_inputs)).tolist()
# EVOLVE-BLOCK-END
