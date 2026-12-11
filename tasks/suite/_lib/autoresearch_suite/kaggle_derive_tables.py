"""Derivation of the prepared files of the Kaggle competitions added as community tasks (kaggle-<slug>).

Called by scripts/prepare_kaggle.py like kaggle_derive.py: every function takes ``raw`` (source id -> local
path of the verified download) and returns ``({relative path: bytes}, summary)``. Downloads are parsed as
data only (csv, zip and tar members read as bytes; nothing is unpickled or executed).

Splits

* ``champs`` and ``lmsys`` replay the split of MLE-bench's prepare.py (openai/mle-bench at 507f92e1):
  ``sklearn.model_selection.train_test_split(..., test_size=0.1, random_state=0)``, which is
  ``mlebench_split`` below (numpy RandomState(0) permutation; the first ceil(0.1 n) entries are the test
  set). For ``lmsys`` the function checks that its tables are byte-identical to the files MLE-bench
  prepares from Kaggle's download (MD5 checksums of MLE-bench's checksums.yaml).
* ``covertype`` and ``bike`` use the competitions' own train/test definitions, which are rules on the
  public source tables (first 15,120 records; days 1-19 of each month), with the source's labels for the
  competition test rows. ``covertype`` writes both parts in a seeded order without record numbers, because
  the order of the source file carries the labels (see ``covertype_tables``).
"""
from __future__ import annotations

import gzip
import hashlib
import io
import math
import tarfile
import zipfile

import numpy as np
import pandas as pd

from .kaggle_derive import csv_bytes, npz_bytes

CHAMPS_TYPES = ["1JHC", "1JHN", "2JHC", "2JHH", "2JHN", "3JHC", "3JHH", "3JHN"]
CHAMPS_ELEMENTS = {"H": 1, "C": 6, "N": 7, "O": 8, "F": 9}
LMSYS_CLASSES = ["winner_model_a", "winner_model_b", "winner_tie"]
LMSYS_TEST_COLUMNS = ["id", "prompt", "response_a", "response_b"]
# MD5 of the files MLE-bench prepares from Kaggle's lmsys-chatbot-arena download (its checksums.yaml at 507f92e1)
LMSYS_MLEBENCH_MD5 = {"private/answers.csv": "43ef7dc300c731231796afc046cf4230", "public/train.csv": "e11dec14f6fc839a97fb21abcaebdaa4",
                      "public/test.csv": "fa5d6d46adf7cfa5d7f7dc3ef3e358c8", "public/sample_submission.csv": "e67f89b25eb382df62d821e72bed8d4b"}
COVERTYPE_COLUMNS = (["Elevation", "Aspect", "Slope", "Horizontal_Distance_To_Hydrology", "Vertical_Distance_To_Hydrology",
                      "Horizontal_Distance_To_Roadways", "Hillshade_9am", "Hillshade_Noon", "Hillshade_3pm",
                      "Horizontal_Distance_To_Fire_Points"] + [f"Wilderness_Area{i}" for i in range(1, 5)]
                     + [f"Soil_Type{i}" for i in range(1, 41)])
COVERTYPE_TRAIN_ROWS = 15120  # covtype.info: first 11,340 records training subset, next 3,780 validation subset
BIKE_FEATURES = ["datetime", "season", "holiday", "workingday", "weather", "temp", "atemp", "humidity", "windspeed"]
BIKE_TARGETS = ["casual", "registered", "count"]


def mlebench_split(n, test_size=0.1, seed=0):
    """Positions (train, test) that sklearn's train_test_split(range(n), test_size, random_state=seed) returns.

    scikit-learn's ShuffleSplit draws ``RandomState(seed).permutation(n)``; the first ceil(test_size * n)
    entries are the test positions and the following floor((1 - test_size) * n) the training positions,
    both in permutation order (tests/test_kaggle_tables.py compares with scikit-learn itself).
    """
    n_test = math.ceil(test_size * n)
    n_train = math.floor((1.0 - test_size) * n)
    permutation = np.random.RandomState(seed).permutation(n)
    return permutation[n_test:n_test + n_train], permutation[:n_test]


def _md5(payload):
    return hashlib.md5(payload).hexdigest()


def _frame_csv(frame):
    """CSV bytes exactly as MLE-bench writes its prepared tables (pandas to_csv, no index)."""
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")


# --- CHAMPS scalar coupling (Predicting Molecular Properties) -------------------------------------------------

def _tar_members(path, names):
    """Bytes of the named members of a .tar.gz, read in one streaming pass."""
    found = {}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if member.isfile() and member.name in names:
                found[member.name] = archive.extractfile(member).read()
                if len(found) == len(names):
                    break
    missing = sorted(set(names) - set(found))
    if missing:
        raise RuntimeError(f"{path}: archive members missing: {missing}")
    return found


def champs_tables(couplings, structures, test_size=0.1, seed=0):
    """Arrays of the training and test parts of MLE-bench's molecule-grouped split.

    MLE-bench's prepare.py splits ``list(train.groupby("molecule_name"))`` (groups in sorted name order) with
    train_test_split(test_size=0.1, random_state=0) and concatenates the groups in the order the split
    returns them; rows keep their file order inside a molecule. The same row order is produced here.
    """
    names = np.sort(couplings["molecule_name"].unique())
    train_groups, test_groups = mlebench_split(len(names), test_size, seed)
    group_of_row = pd.Categorical(couplings["molecule_name"], categories=names).codes
    atom_group = pd.Categorical(structures["molecule_name"], categories=names).codes
    type_codes = pd.Categorical(couplings["type"], categories=CHAMPS_TYPES).codes
    if (type_codes < 0).any():
        raise RuntimeError("unknown coupling type in the source table")
    elements = structures["atom"].map(CHAMPS_ELEMENTS)
    if elements.isna().any():
        raise RuntimeError("unknown element in the structure table")
    elements = elements.to_numpy(dtype=np.int8)
    atom_index = structures["atom_index"].to_numpy()
    xyz = structures[["x", "y", "z"]].to_numpy(dtype=np.float64)
    parts = {}
    for part, groups in (("train", train_groups), ("test", test_groups)):
        rank = np.full(len(names), -1, dtype=np.int64)
        rank[groups] = np.arange(len(groups))
        row_rank = rank[group_of_row]
        rows = np.flatnonzero(row_rank >= 0)
        rows = rows[np.argsort(row_rank[rows], kind="stable")]
        atom_rank = np.where(atom_group >= 0, rank[np.maximum(atom_group, 0)], -1)
        atoms = np.flatnonzero(atom_rank >= 0)
        atoms = atoms[np.lexsort((atom_index[atoms], atom_rank[atoms]))]
        counts = np.bincount(atom_rank[atoms], minlength=len(groups))
        start = np.concatenate([[0], np.cumsum(counts)]).astype(np.int64)
        if not (atom_index[atoms] == np.arange(len(atoms)) - start[atom_rank[atoms]]).all():
            raise RuntimeError("atom indices of a molecule are not 0..n-1")
        molecule = row_rank[rows].astype(np.int32)
        index_0 = couplings["atom_index_0"].to_numpy()[rows].astype(np.int16)
        index_1 = couplings["atom_index_1"].to_numpy()[rows].astype(np.int16)
        if (index_0 >= counts[molecule]).any() or (index_1 >= counts[molecule]).any() or min(index_0.min(), index_1.min()) < 0:
            raise RuntimeError("a coupling refers to an atom outside its molecule")
        parts[part] = {"id": couplings["id"].to_numpy()[rows].astype(np.int64), "molecule": molecule, "atom_index_0": index_0,
                       "atom_index_1": index_1, "type": type_codes[rows].astype(np.int8),
                       "scalar_coupling_constant": couplings["scalar_coupling_constant"].to_numpy(dtype=np.float64)[rows],
                       "molecule_name": names[groups].astype("U16"), "molecule_atom_start": start,
                       "atom_element": elements[atoms], "atom_xyz": xyz[atoms]}
    return parts


def champs(raw):
    members = _tar_members(raw["champs-kaggle-dataset"], ("data_train.csv", "structures.csv"))
    couplings = pd.read_csv(io.BytesIO(members["data_train.csv"]))
    structures = pd.read_csv(io.BytesIO(members["structures.csv"]))
    assert list(couplings.columns) == ["id", "molecule_name", "atom_index_0", "atom_index_1", "type", "scalar_coupling_constant"]
    assert couplings["id"].is_unique and len(couplings) == 4658147
    parts = champs_tables(couplings, structures)
    train, test = parts["train"], parts["test"]
    public_test = {key: value for key, value in test.items() if key != "scalar_coupling_constant"}
    labels = {key: test[key] for key in ("id", "type", "scalar_coupling_constant")}
    return {
        "champs/public/train.npz": npz_bytes(train),
        "champs/public/test.npz": npz_bytes(public_test),
        "champs/private/test_labels.npz": npz_bytes(labels),
    }, {"molecules": int(len(train["molecule_name"]) + len(test["molecule_name"])), "train_molecules": int(len(train["molecule_name"])),
        "test_molecules": int(len(test["molecule_name"])), "train_couplings": int(len(train["id"])), "test_couplings": int(len(test["id"])),
        "test_couplings_per_type": {name: int((test["type"] == k).sum()) for k, name in enumerate(CHAMPS_TYPES)},
        "first_test_molecules": [str(x) for x in test["molecule_name"][:3]], "first_test_ids": [int(x) for x in test["id"][:3]]}


# --- LMSYS Chatbot Arena human preference predictions ---------------------------------------------------------

def lmsys(raw):
    """MLE-bench's prepare.py, unchanged in effect: 90/10 split of the competition training file (random_state 0)."""
    old_train = pd.read_csv(raw["lmsys-train"])
    assert list(old_train.columns) == ["id", "model_a", "model_b", "prompt", "response_a", "response_b", *LMSYS_CLASSES]
    assert old_train["id"].is_unique
    train_rows, test_rows = mlebench_split(len(old_train))
    new_train, answers = old_train.iloc[train_rows], old_train.iloc[test_rows]
    assert (answers[LMSYS_CLASSES].sum(axis=1) == 1).all() and answers[LMSYS_CLASSES].isin([0, 1]).all().all()
    new_test = answers[LMSYS_TEST_COLUMNS]
    sample = answers[["id"]].copy()
    for column in LMSYS_CLASSES:
        sample[column] = 0.3333333333333333
    files = {"private/answers.csv": _frame_csv(answers), "public/train.csv": _frame_csv(new_train),
             "public/test.csv": _frame_csv(new_test), "public/sample_submission.csv": _frame_csv(sample)}
    md5 = {name: _md5(payload) for name, payload in files.items()}
    if md5 != LMSYS_MLEBENCH_MD5:
        raise RuntimeError(f"lmsys: prepared tables differ from MLE-bench's checksums ({md5}); the pandas CSV writer or the source changed")
    return {
        "lmsys/public/train.csv": files["public/train.csv"],
        "lmsys/public/test.csv": files["public/test.csv"],
        "lmsys/private/test_labels.csv": csv_bytes(["id", *LMSYS_CLASSES], answers[["id", *LMSYS_CLASSES]].itertuples(index=False)),
    }, {"rows": len(old_train), "train": len(new_train), "test": len(answers), "mle_bench_md5_reproduced": sorted(md5),
        "test_class_counts": {c: int(answers[c].sum()) for c in LMSYS_CLASSES}}


# --- Forest cover type (UCI Covertype) ------------------------------------------------------------------------

def covertype_tables(table, train_rows=COVERTYPE_TRAIN_ROWS, seed=0):
    """Training and test arrays of the competition split, each in a seeded presentation order.

    The competition's training set is the first ``train_rows`` records and its test set the remaining ones.
    In the source file neighbouring test records share the cover type with probability 0.96, so the record
    order (and the record number, the competition's Id) would tell a candidate about the labels; both parts
    are therefore written in the order of a numpy RandomState(seed) permutation and without record numbers.
    Returns (train, test, test_record_numbers); the last array stays in the private file.
    """
    table = np.asarray(table)
    features, labels = table[:, :54].astype(np.int16), table[:, 54].astype(np.int8)
    rng = np.random.RandomState(seed)
    train_order = rng.permutation(train_rows)
    test_order = train_rows + rng.permutation(len(table) - train_rows)
    train = {"features": features[train_order], "labels": labels[train_order]}
    test = {"features": features[test_order], "labels": labels[test_order]}
    return train, test, (test_order + 1).astype(np.int32)


def covertype(raw):
    """Competition split: the first 15,120 records (UCI's training and validation subsets) train, the other 565,892 test."""
    with zipfile.ZipFile(raw["covertype-uci"]) as archive:
        table = np.loadtxt(io.BytesIO(gzip.decompress(archive.read("covtype.data.gz"))), delimiter=",", dtype=np.int32)
    assert table.shape == (581012, 55), table.shape
    features, labels = table[:, :54], table[:, 54]
    assert features.min() >= np.iinfo(np.int16).min and features.max() <= np.iinfo(np.int16).max
    assert set(np.unique(labels)) == set(range(1, 8))
    assert (features[:, 10:14].sum(axis=1) == 1).all() and (features[:, 14:].sum(axis=1) == 1).all()
    n = COVERTYPE_TRAIN_ROWS
    assert (np.bincount(labels[:n], minlength=8)[1:] == n // 7).all(), "the competition training set has 2,160 records per class"
    train, test, record_numbers = covertype_tables(table)
    neighbours = float(np.mean(labels[n + 1:] == labels[n:-1]))
    shuffled = float(np.mean(test["labels"][1:] == test["labels"][:-1]))
    return {
        "covertype/public/train.npz": npz_bytes(train),
        "covertype/public/test.npz": npz_bytes({"features": test["features"]}),
        "covertype/private/test_labels.npz": npz_bytes({"labels": test["labels"], "record_numbers": record_numbers}),
    }, {"records": int(len(table)), "train": n, "test": int(len(table) - n), "first_record": [int(v) for v in table[0, :10]] + [int(labels[0])],
        "test_class_counts": {str(k): int(v) for k, v in enumerate(np.bincount(labels[n:], minlength=8)) if k},
        "neighbour_label_agreement_source_order": round(neighbours, 4), "neighbour_label_agreement_presentation_order": round(shuffled, 4)}


# --- Bike sharing demand (UCI Bike Sharing) -------------------------------------------------------------------

def _restored(values, scale, places):
    """A normalised UCI column in its original unit: value * scale, rounded to the unit's decimals."""
    return [round(float(v) * scale, places) for v in values]


def bike_tables(hour):
    """Competition tables from UCI's hour.csv: units restored, days 1-19 of each month train, later days test."""
    stamp = pd.to_datetime(hour["dteday"]) + pd.to_timedelta(hour["hr"], unit="h")
    assert stamp.is_unique and stamp.is_monotonic_increasing
    humidity = np.asarray(hour["hum"], dtype=np.float64) * 100
    assert np.abs(humidity - np.round(humidity)).max() < 1e-6, "relative humidity is a whole percentage"
    table = pd.DataFrame({
        "datetime": stamp.dt.strftime("%Y-%m-%d %H:%M:%S"), "season": hour["season"], "holiday": hour["holiday"],
        "workingday": hour["workingday"], "weather": hour["weathersit"],
        # the UCI readme gives the normalisations: temp / 41, atemp / 50, hum / 100, windspeed / 67
        "temp": _restored(hour["temp"], 41, 2), "atemp": _restored(hour["atemp"], 50, 3),
        "humidity": np.round(humidity).astype(int), "windspeed": _restored(hour["windspeed"], 67, 4),
        "casual": hour["casual"], "registered": hour["registered"], "count": hour["cnt"]})
    assert (table["casual"] + table["registered"] == table["count"]).all()
    is_train = (stamp.dt.day <= 19).to_numpy()
    return table[is_train], table[~is_train]


def bike(raw):
    with zipfile.ZipFile(raw["bike-uci"]) as archive:
        hour = pd.read_csv(io.BytesIO(archive.read("hour.csv")))
    assert len(hour) == 17379
    train, test = bike_tables(hour)
    return {
        "bike/public/train.csv": csv_bytes(BIKE_FEATURES + BIKE_TARGETS, train[BIKE_FEATURES + BIKE_TARGETS].itertuples(index=False)),
        "bike/public/test.csv": csv_bytes(BIKE_FEATURES, test[BIKE_FEATURES].itertuples(index=False)),
        "bike/private/test_labels.csv": csv_bytes(["datetime", "count"], test[["datetime", "count"]].itertuples(index=False)),
    }, {"hours": len(hour), "train": len(train), "test": len(test), "first_test_datetime": test["datetime"].iloc[0],
        "first_train_row": [str(v) for v in train.iloc[0].tolist()]}
