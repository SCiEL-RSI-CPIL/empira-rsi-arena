"""Derivations of the prepared chemistry-literature files from the pinned raw downloads.

``scripts/prepare_chemistry_literature.py`` downloads every raw source listed in
``catalog/chemistry_literature-data-lock.json``, verifies its SHA-256 and calls the
deriver registered here for each prepared file. Raw files are parsed as text
(CSV, semicolon-separated text); nothing in them is executed. Derived files are
byte-stable functions of the raw payloads and are verified against the lock.

Splits are fixed here, not at evaluation time:

* a source that defines its own split keeps it (deoxyfluorination: the 640
  screening reactions train, the 100 reactions of the five validation alcohols
  test, as in Nielsen et al. 2018);
* a source without a split gets a deterministic K-fold assignment
  (``fold_assignment``): the groups that must stay together (the same molecule
  written twice, all reactions of one reactant) are ordered by the SHA-256 of a
  salted group key and dealt to the folds in turn. The assignment does not
  depend on the row order of the file or on a random number generator.

Grouping needs chemical identity, so RDKit is imported by the derivers that
group (canonical SMILES decide which rows are the same molecule; the stored
group key is the smallest raw string of the group, so the derived bytes do not
depend on how a given RDKit version writes canonical SMILES).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json

N_FOLDS = 5
FREESOLV_FIELDS = 10
DEOXYFLUORINATION_TEST_ALCOHOLS = ("1ag", "1ah", "1ai", "1aj", "1ak")
PHOTOSWITCH_TARGET = "E isomer pi-pi* wavelength in nm"
PHOTOSWITCH_TDDFT = {"cam_b3lyp": "CAM-B3LYP/6-31G** DFT E isomer pi-pi* wavelength in nm",
                     "pbe0": "PBE0 DFT E isomer pi-pi* wavelength in nm"}


def dumps(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def fold_assignment(group_keys, n_folds=N_FOLDS, salt=""):
    """Fold index of every item; items with equal group key share a fold.

    Distinct keys are ordered by SHA-256(salt + ':' + key) and dealt to folds
    0..n_folds-1 in turn, so fold sizes differ by at most one group.
    """
    if n_folds < 2:
        raise ValueError("at least two folds are needed")
    distinct = sorted(set(group_keys), key=lambda key: (hashlib.sha256(f"{salt}:{key}".encode("utf-8")).hexdigest(), key))
    if len(distinct) < n_folds:
        raise ValueError("fewer groups than folds")
    fold_of = {key: position % n_folds for position, key in enumerate(distinct)}
    return [fold_of[key] for key in group_keys]


def molecule_group_keys(smiles):
    """One key per molecule: rows with the same RDKit canonical SMILES get the same key (their smallest raw string)."""
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    canonical = []
    for text in smiles:
        molecule = Chem.MolFromSmiles(text)
        if molecule is None:
            raise ValueError(f"RDKit cannot parse SMILES {text!r}")
        canonical.append(Chem.MolToSmiles(molecule))
    smallest = {}
    for text, key in zip(smiles, canonical):
        smallest[key] = min(text, smallest.get(key, text))
    return [smallest[key] for key in canonical]


def reaction_group_keys(reactants, products):
    """One key per reaction: all reactions of one reactant share a key, and so do a reaction and its exact reverse.

    Molecules are compared as RDKit canonical SMILES after removing atom-map
    numbers (explicit hydrogens stay). Reactant groups that are linked by a
    forward/reverse pair (A -> B and B -> A both present) are merged; the key of
    a group is the smallest raw reactant string in it.
    """
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    cache = {}

    def identity(text):
        if text not in cache:
            molecule = Chem.MolFromSmiles(text)
            if molecule is None:
                raise ValueError(f"RDKit cannot parse SMILES {text!r}")
            for atom in molecule.GetAtoms():
                atom.SetAtomMapNum(0)
            cache[text] = Chem.MolToSmiles(molecule)
        return cache[text]

    left = [identity(text) for text in reactants]
    right = [identity(text) for text in products]
    parent = {key: key for key in set(left)}

    def find(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    pairs = set(zip(left, right))
    for reactant, product in sorted(pairs):
        if (product, reactant) in pairs:
            a, b = find(reactant), find(product)
            if a != b:
                parent[max(a, b)] = min(a, b)
    smallest = {}
    for raw, key in zip(reactants, left):
        root = find(key)
        smallest[root] = min(raw, smallest.get(root, raw))
    return [smallest[find(key)] for key in left]


def number(text, what):
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise ValueError(f"{what}: {text!r} is not a number") from None
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"{what}: {text!r} is not finite")
    return value


def derive_freesolv(payloads):
    """FreeSolv database.txt: id; SMILES; name; experimental value; uncertainty; calculated value; uncertainty; ..."""
    text = payloads["freesolv-database"].decode("utf-8")
    header = [line for line in text.splitlines() if line.startswith("#")]
    rows = [[field.strip() for field in line.split(";")] for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if any(len(row) != FREESOLV_FIELDS for row in rows):
        raise ValueError("FreeSolv rows must have 10 semicolon-separated fields")
    ids = [row[0] for row in rows]
    smiles = [row[1] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("FreeSolv compound ids repeat")
    keys = molecule_group_keys(smiles)
    if len(set(keys)) != len(keys):
        raise ValueError("FreeSolv contains the same molecule twice")
    return dumps({
        "dataset": "freesolv", "source": header[0].lstrip("#").strip(), "property": "experimental hydration free energy",
        "unit": "kcal/mol", "n_folds": N_FOLDS,
        "items": [{"id": row[0], "smiles": row[1], "name": row[2]} for row in rows],
        "values": [number(row[3], row[0]) for row in rows],
        "experimental_uncertainty": [number(row[4], row[0]) for row in rows],
        "folds": fold_assignment(keys, N_FOLDS, "freesolv"),
        "reference": {"gaff_alchemical_calculation": [number(row[5], row[0]) for row in rows]},
    })


def derive_esol(payloads):
    """Delaney's 1128 compounds: measured log10 solubility (mol/L) and the ESOL equation's estimate of each."""
    rows = list(csv.DictReader(io.StringIO(payloads["esol-delaney-processed"].decode("utf-8"))))
    needed = ("Compound ID", "ESOL predicted log solubility in mols per litre", "measured log solubility in mols per litre", "smiles")
    if not rows or any(column not in rows[0] for column in needed):
        raise ValueError("unexpected ESOL header")
    smiles = [row["smiles"].strip() for row in rows]
    return dumps({
        "dataset": "esol", "source": "delaney-processed.csv (Delaney 2004, as distributed by DeepChem)",
        "property": "measured log10 aqueous solubility", "unit": "log10(mol/L)", "n_folds": N_FOLDS,
        "items": [{"id": f"esol-{position + 1:04d}", "smiles": text, "name": row["Compound ID"].strip()}
                  for position, (row, text) in enumerate(zip(rows, smiles))],
        "values": [number(row["measured log solubility in mols per litre"], row["Compound ID"]) for row in rows],
        "folds": fold_assignment(molecule_group_keys(smiles), N_FOLDS, "esol"),
        "reference": {"esol_equation": [number(row["ESOL predicted log solubility in mols per litre"], row["Compound ID"]) for row in rows]},
    })


def derive_photoswitch(payloads):
    """Photoswitch dataset: rows with a measured E-isomer pi-pi* wavelength; TD-DFT values where the file has them."""
    rows = list(csv.DictReader(io.StringIO(payloads["photoswitch-dataset"].decode("utf-8"))))
    if not rows or PHOTOSWITCH_TARGET not in rows[0] or "SMILES" not in rows[0] or any(c not in rows[0] for c in PHOTOSWITCH_TDDFT.values()):
        raise ValueError("unexpected photoswitch header")
    kept = [row for row in rows if row[PHOTOSWITCH_TARGET].strip()]
    smiles = [row["SMILES"].strip() for row in kept]

    def optional(row, column):
        return number(row[column], column) if row[column].strip() else None

    return dumps({
        "dataset": "photoswitch", "source": "photoswitches.csv (Griffiths et al. 2022)",
        "property": "experimental pi-pi* transition wavelength of the E isomer", "unit": "nm", "n_folds": N_FOLDS,
        "items": [{"id": f"photoswitch-{int(row['']):03d}", "smiles": text, "name": ""} for row, text in zip(kept, smiles)],
        "values": [number(row[PHOTOSWITCH_TARGET], "wavelength") for row in kept],
        "folds": fold_assignment(molecule_group_keys(smiles), N_FOLDS, "photoswitch"),
        "reference": {name: [optional(row, column) for row in kept] for name, column in PHOTOSWITCH_TDDFT.items()},
    })


def derive_barriers(payloads):
    """Grambow et al.: atom-mapped reactant and product SMILES with the wB97X-D3/def2-TZVP activation energy."""
    rows = list(csv.DictReader(io.StringIO(payloads["grambow-wb97xd3"].decode("utf-8"))))
    if not rows or list(rows[0]) != ["idx", "rsmi", "psmi", "ea", "dh"]:
        raise ValueError("unexpected barrier-height header")
    reactants = [row["rsmi"] for row in rows]
    products = [row["psmi"] for row in rows]
    return dumps({
        "dataset": "barriers", "source": "wb97xd3.csv (Grambow, Pattanaik and Green 2020, version 1.0.1)",
        "property": "activation energy (transition state minus reactant, electronic energy plus zero-point energy)",
        "unit": "kcal/mol", "n_folds": N_FOLDS,
        "items": [{"id": f"rxn-{int(row['idx']):05d}", "reactant": row["rsmi"], "product": row["psmi"]} for row in rows],
        "values": [number(row["ea"], row["idx"]) for row in rows],
        "folds": fold_assignment(reaction_group_keys(reactants, products), N_FOLDS, "barriers"),
    })


def derive_deoxyfluorination(payloads):
    """Nielsen et al.: 640 screening reactions (train) and 100 reactions of five validation alcohols (test)."""
    parts = {name: list(csv.DictReader(io.StringIO(payloads[f"deoxyfluorination-{name}"].decode("utf-8"))))
             for name in ("train", "test", "smiles")}
    reactions = parts["train"] + parts["test"]
    if len(parts["train"]) != 640 or len(parts["test"]) != 100 or len(parts["smiles"]) != 740:
        raise ValueError("unexpected deoxyfluorination table sizes")
    descriptors = [column for column in parts["train"][0] if column not in ("alcohol", "base", "sulfonyl.fluoride", "yield")]
    if len(descriptors) != 23 or list(parts["test"][0]) != list(parts["train"][0]):
        raise ValueError("unexpected deoxyfluorination descriptor columns")
    items, values = [], []
    for position, (row, structure) in enumerate(zip(reactions, parts["smiles"])):
        if int(structure["index"]) != position + 1 or number(row["yield"], "yield") != number(structure["yield"], "yield"):
            raise ValueError(f"deoxyfluorination row {position + 1}: descriptor and SMILES tables disagree")
        items.append({"id": f"deoxyf-{position + 1:03d}", "alcohol": row["alcohol"], "base": row["base"],
                      "sulfonyl_fluoride": row["sulfonyl.fluoride"], "alcohol_smiles": structure["substrate_SMILES"],
                      "base_smiles": structure["base_SMILES"], "sulfonyl_fluoride_smiles": structure["fluoride_SMILES"],
                      "descriptors": {column: number(row[column], column) for column in descriptors}})
        values.append(number(row["yield"], "yield"))
    for field, structure in (("alcohol", "alcohol_smiles"), ("base", "base_smiles"), ("sulfonyl_fluoride", "sulfonyl_fluoride_smiles")):
        names = {}
        for item in items:
            if names.setdefault(item[field], item[structure]) != item[structure]:
                raise ValueError(f"{field} {item[field]} has two structures")
    split = ["train"] * 640 + ["test"] * 100
    train_alcohols = {item["alcohol"] for item, part in zip(items, split) if part == "train"}
    test_alcohols = {item["alcohol"] for item, part in zip(items, split) if part == "test"}
    if test_alcohols != set(DEOXYFLUORINATION_TEST_ALCOHOLS) or train_alcohols & test_alcohols or len(train_alcohols) != 32:
        raise ValueError("deoxyfluorination split does not hold out the five validation alcohols")
    return dumps({
        "dataset": "deoxyfluorination", "source": "deoxyF/rxns (Nielsen et al. 2018, as compiled in ochem-data)",
        "property": "reaction yield", "unit": "percent", "descriptor_names": descriptors,
        "items": items, "values": values, "split": split,
    })


DERIVERS = {
    "freesolv.json": (("freesolv-database",), derive_freesolv),
    "esol.json": (("esol-delaney-processed",), derive_esol),
    "photoswitch.json": (("photoswitch-dataset",), derive_photoswitch),
    "barriers.json": (("grambow-wb97xd3",), derive_barriers),
    "deoxyfluorination.json": (("deoxyfluorination-train", "deoxyfluorination-test", "deoxyfluorination-smiles"), derive_deoxyfluorination),
}
