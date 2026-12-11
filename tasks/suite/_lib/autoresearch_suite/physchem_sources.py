"""Derivations of the prepared physical-chemistry files from the pinned raw downloads.

``scripts/prepare_physical_chemistry.py`` downloads every raw source listed in
``catalog/physical_chemistry-data-lock.json``, verifies its SHA-256 and calls
the deriver registered here for each prepared file. Derived files are
byte-stable functions of the raw payloads and are verified against the lock.
Downloads are parsed as data only: CSV and JSON with the standard library,
``.npz`` archives with ``numpy.load(allow_pickle=False)``. Nothing is executed.

Splits
------
rMD17            the authors' first split (index_train_01.csv, index_test_01.csv; 1,000 + 1,000
                 configurations), indices used as zero-based row numbers of the trajectory arrays.
METLIN SMRT      the source defines no split. Molecules are ordered by the SHA-256 of their PubChem
                 identifier (independent of the retention time); the first 7,500 are training, the
                 next 2,500 test (the 75/25 ratio of the paper on a 10,000-molecule subsample).
Polymer Tg       the authors' labels (column Train_Test_Label; 599 train, 67 test).
Adsorption       the paper's split indices are unpublished. Pure metals are training rows as in the
                 paper; the other rows are ordered by the SHA-256 of "<table>:<row number>" and the
                 first round(0.15 N) of them are the test set.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re

SMRT_SUBSAMPLE = 10000
SMRT_TRAIN = 7500
RMD17_SPLIT = "01"
ADSORPTION_TEST_FRACTION = 0.15
ADSORPTION_COLUMNS = ["Biaxial Strain", "PSI", "outer electrons A", "outer electrons B", "Unit cell volume", "WEN", "WIE",
                      "WAR", "GCN", "Eads", "label", "Binding site", "Material", "adsorbate"]
ADSORPTION_INPUTS = (("Biaxial Strain", "biaxial_strain_percent"), ("PSI", "psi"), ("outer electrons A", "outer_electrons_a"),
                     ("outer electrons B", "outer_electrons_b"), ("Unit cell volume", "unit_cell_volume"), ("WEN", "wen"),
                     ("WIE", "wie"), ("WAR", "war"), ("GCN", "gcn"), ("Binding site", "binding_site"),
                     ("Material", "material"), ("adsorbate", "adsorbate"))
TG_COLUMNS = ["ID", "Poly1", "Poly2", "SMILES_0", "SMILES_1", "comp_0", "comp_1", "Tg(K)", "UNIQ_INDEX", "Actual", "Predict",
              "Predict_Error", "Train_Test_Label"]


def dumps(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("utf-8")


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_indices(payload, count=1000):
    """Whitespace-separated non-negative integers of an rMD17 index file."""
    values = [int(token) for token in payload.decode("ascii").split()]
    if len(values) != count or len(set(values)) != count or min(values) < 0:
        raise ValueError(f"expected {count} distinct non-negative indices, got {len(values)}")
    return values


def rmd17_deriver(molecule):
    def derive(payloads):
        import numpy as np
        archive = np.load(io.BytesIO(payloads[f"rmd17-{molecule}"]), allow_pickle=False)
        charges = archive["nuclear_charges"].astype(int)
        coords, energies, forces = archive["coords"], archive["energies"], archive["forces"]
        frames, atoms = coords.shape[0], len(charges)
        if coords.shape != (frames, atoms, 3) or forces.shape != coords.shape or energies.shape != (frames,):
            raise ValueError(f"unexpected rMD17 array shapes for {molecule}")
        train = parse_indices(payloads[f"rmd17-index-train-{RMD17_SPLIT}"])
        test = parse_indices(payloads[f"rmd17-index-test-{RMD17_SPLIT}"])
        if set(train) & set(test) or max(train + test) >= frames:
            raise ValueError("rMD17 split indices overlap or exceed the trajectory length")

        def part(indices):
            rows = np.asarray(indices)
            block = {"coords": coords[rows], "energies": energies[rows], "forces": forces[rows]}
            if not all(np.all(np.isfinite(v)) for v in block.values()):
                raise ValueError("non-finite rMD17 values")
            return {key: value.tolist() for key, value in block.items()}
        return dumps({"molecule": molecule, "atomic_numbers": charges.tolist(), "split": RMD17_SPLIT,
                      "units": {"coords": "angstrom", "energies": "kcal/mol", "forces": "kcal/mol/angstrom"},
                      "train_indices": train, "test_indices": test, "train": part(train), "test": part(test)})
    return derive


def derive_smrt(payloads):
    rows = list(csv.reader(io.StringIO(payloads["smrt-dataset"].decode("utf-8")), delimiter=";"))
    if rows[0] != ["pubchem", "rt", "inchi"]:
        raise ValueError(f"unexpected SMRT header {rows[0]}")
    records = [(row[0].strip(), float(row[1]), row[2].strip()) for row in rows[1:]]
    if len({cid for cid, _, _ in records}) != len(records):
        raise ValueError("SMRT PubChem identifiers are not unique")
    if not all(inchi.startswith("InChI=") and math.isfinite(rt) for _, rt, inchi in records):
        raise ValueError("malformed SMRT record")
    chosen = sorted(records, key=lambda record: sha256_text(record[0]))[:SMRT_SUBSAMPLE]
    return dumps({"property": "reversed-phase retention time", "unit": "s", "source_records": len(records),
                  "selection": "ascending SHA-256 of the PubChem identifier string",
                  "pubchem_cid": [int(cid) for cid, _, _ in chosen], "inchi": [inchi for _, _, inchi in chosen],
                  "retention_time_s": [rt for _, rt, _ in chosen],
                  "train": list(range(SMRT_TRAIN)), "test": list(range(SMRT_TRAIN, SMRT_SUBSAMPLE))})


def derive_polymer_tg(payloads):
    rows = list(csv.DictReader(io.StringIO(payloads["polymer-tg-predictions"].decode("utf-8-sig"))))
    if list(rows[0]) != TG_COLUMNS:
        raise ValueError(f"unexpected polymer Tg columns {list(rows[0])}")
    inputs, targets, published, ids, train, test = [], [], [], [], [], []
    for k, row in enumerate(rows):
        smiles_a, smiles_b = row["SMILES_0"].strip(), row["SMILES_1"].strip()
        percent_a, percent_b = float(row["comp_0"]), float(row["comp_1"])
        tg = float(row["Tg(K)"])
        if abs(tg - float(row["Actual"])) > 1e-9 or abs(percent_a + percent_b - 100.0) > 1e-6:
            raise ValueError(f"inconsistent polymer Tg row {row['ID']}")
        if not smiles_a or any(s and (s.count("[Th]") != 1 or s.count("[Lr]") != 1) for s in (smiles_a, smiles_b)):
            raise ValueError(f"repeat unit without exactly one [Th] and one [Lr] in row {row['ID']}")
        if not smiles_b and percent_a != 100.0:
            raise ValueError(f"homopolymer row {row['ID']} with a composition below 100 per cent")
        inputs.append({"smiles_a": smiles_a, "smiles_b": smiles_b or None, "percent_a": percent_a, "percent_b": percent_b})
        targets.append(tg)
        published.append(float(row["Predict"]))
        ids.append(int(row["ID"]))
        {"train": train, "test": test}[row["Train_Test_Label"]].append(k)
    return dumps({"property": "glass-transition temperature", "unit": "K", "source_ids": ids, "inputs": inputs,
                  "tg_k": targets, "published_predictions_k": published, "train": train, "test": test})


def is_pure_metal(material):
    return re.fullmatch(r"[A-Z][a-z]?", material) is not None


def adsorption_deriver(source, table):
    def derive(payloads):
        raw = json.loads(payloads[source])
        if raw["columns"] != ADSORPTION_COLUMNS:
            raise ValueError(f"unexpected adsorption columns {raw['columns']}")
        column = {name: k for k, name in enumerate(raw["columns"])}
        inputs, targets = [], []
        for row in raw["data"]:
            record = {key: row[column[name]] for name, key in ADSORPTION_INPUTS}
            energy = float(row[column["Eads"]])
            numbers = [record[key] for _, key in ADSORPTION_INPUTS[:9]]
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in numbers + [energy]):
                raise ValueError("non-finite adsorption record")
            inputs.append(record)
            targets.append(energy)
        n_test = round(ADSORPTION_TEST_FRACTION * len(inputs))
        alloys = [k for k, record in enumerate(inputs) if not is_pure_metal(record["material"])]
        test = sorted(sorted(alloys, key=lambda k: sha256_text(f"{table}:{k}"))[:n_test])
        held = set(test)
        train = [k for k in range(len(inputs)) if k not in held]
        return dumps({"property": "DFT adsorption energy", "unit": "eV", "table": table, "inputs": inputs, "eads_ev": targets,
                      "train": train, "test": test})
    return derive


RMD17_INDEX = (f"rmd17-index-train-{RMD17_SPLIT}", f"rmd17-index-test-{RMD17_SPLIT}")
DERIVERS = {
    "rmd17/aspirin.json": (("rmd17-aspirin",) + RMD17_INDEX, rmd17_deriver("aspirin")),
    "rmd17/ethanol.json": (("rmd17-ethanol",) + RMD17_INDEX, rmd17_deriver("ethanol")),
    "smrt/retention_time_subsample.json": (("smrt-dataset",), derive_smrt),
    "polymer_tg/experimental_tg.json": (("polymer-tg-predictions",), derive_polymer_tg),
    "adsorption/hydrogen.json": (("adsorption-hydrogen",), adsorption_deriver("adsorption-hydrogen", "hydrogen")),
    "adsorption/oxygen_hydroxyl.json": (("adsorption-oxygen-hydroxyl",),
                                        adsorption_deriver("adsorption-oxygen-hydroxyl", "oxygen_hydroxyl")),
}
