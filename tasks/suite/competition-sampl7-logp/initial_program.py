"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
from rdkit import Chem
from rdkit.Chem import Crippen


def predict(smiles):
    # Wildman-Crippen atom-contribution log P of the largest fragment (counter-ions are dropped).
    values = []
    for text in smiles:
        molecule = Chem.MolFromSmiles(text)
        fragments = Chem.GetMolFrags(molecule, asMols=True)
        largest = max(fragments, key=lambda fragment: fragment.GetNumHeavyAtoms())
        values.append(float(Crippen.MolLogP(largest)))
    return values
# EVOLVE-BLOCK-END
