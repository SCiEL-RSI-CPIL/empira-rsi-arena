#!/usr/bin/env python3
"""Fetch the instances and held-out values of the competition tasks into data/competitions/ of the task cache.

Sources and prepared files are pinned in catalog/competitions-data-lock.json
(URL, SHA-256, size, licence). A source is downloaded once into the raw cache
(competitions-raw of the task cache, ARENA_TASK_CACHE_DIR, default ~/.cache/empira/tasks;
or the directory named by ARTASK_COMPETITIONS_RAW)
and checked against its digest; each prepared file is built from its sources
by a deterministic builder (a verbatim copy, an xz decompression, or a table
join written as canonical JSON) and checked against its own digest. Downloads
are parsed, never executed. Never run during scoring.

    python3 scripts/prepare_competitions.py            # download what is missing, verify everything
    python3 scripts/prepare_competitions.py --check    # verify only (no network)
    python3 scripts/prepare_competitions.py --pin      # maintainers: record the digests of a reviewed download

The organisers' best solutions and result tables are not handled here: they
are fetched by scripts/human_results_competitions.py into human-results/ of the
task cache and never enter the data directory that evaluators read.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import lzma
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))

from arena_task_paths import cache_path, data_root  # noqa: E402

LOCK = ROOT / "catalog" / "competitions-data-lock.json"
DATA = data_root() / "competitions"
RAW = Path(os.environ.get("ARTASK_COMPETITIONS_RAW") or cache_path("competitions-raw"))
USER_AGENT = "pinned-data-fetch/1"
MAX_BYTES = 64 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_atomic(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(payload)
        name = stream.name
    os.chmod(name, 0o644)
    os.replace(name, path)


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{url}: larger than {MAX_BYTES} bytes")
    return data


def source_bytes(source, check_only, pin):
    """Bytes of a locked source, from the raw cache or (when allowed) the network."""
    path = RAW / source["cache_name"]
    if path.is_file():
        data = path.read_bytes()
        if pin or (len(data) == source.get("size_bytes") and digest(data) == source.get("sha256")):
            return data
    if check_only:
        return None
    data = download(source["url"])
    if not pin and (len(data) != source.get("size_bytes") or digest(data) != source.get("sha256")):
        raise ValueError(f"{source['url']}: download does not match the locked size/SHA-256")
    write_atomic(path, data)
    return data


def canonical_json(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


# ---------------------------------------------------------------- builders

def build_copy(blobs):
    (data,) = blobs
    return data


def build_unxz(blobs):
    (data,) = blobs
    out = lzma.decompress(data)
    json.loads(out.decode("utf-8"))  # the instance collection serves JSON
    return out


def rows(blob):
    return list(csv.reader(io.StringIO(blob.decode("utf-8-sig"))))


def build_sampl_logp(blobs, challenge, id_suffix=""):
    """Join the challenge's input SMILES with the measured log P values, in the order of the input file."""
    molecules, measurements = (rows(b) for b in blobs)
    smiles = {}
    for row in molecules[1:]:
        if row and row[0].strip():
            name = row[0].strip()
            if id_suffix:
                if not name.endswith(id_suffix):
                    raise ValueError(f"unexpected molecule identifier {name}")
                name = name[:-len(id_suffix)]
            smiles[name] = row[1].strip()
    header = [h.strip() for h in measurements[0]]
    id_col, value_col, sem_col = header.index("Molecule ID"), header.index("logP mean"), header.index("logP SEM")
    measured = {row[id_col].strip(): (float(row[value_col]), float(row[sem_col])) for row in measurements[1:] if row and row[0].strip()}
    if set(measured) != set(smiles):
        raise ValueError(f"{challenge}: the input molecules and the measured molecules differ")
    ids = list(smiles)
    return canonical_json({"challenge": challenge, "ids": ids, "smiles": [smiles[i] for i in ids],
                           "logp": [measured[i][0] for i in ids], "logp_sem": [measured[i][1] for i in ids]})


def build_sampl6_logp(blobs):
    return build_sampl_logp(blobs, "SAMPL6 Part II log P")


def build_sampl7_logp(blobs):
    return build_sampl_logp(blobs, "SAMPL7 log P", id_suffix="_micro000")


def m4_table(blob):
    table = {}
    for row in rows(blob)[1:]:
        if not row or not row[0].strip():
            continue
        values = [float(x) for x in row[1:] if x.strip() not in ("", "NA")]
        table[row[0].strip()] = values
    return table


def build_m4_weekly(blobs):
    """Training and test parts of the 359 weekly M4 series (frequency 1, horizon 13 in the competition)."""
    train, test = (m4_table(b) for b in blobs)
    if list(train) != list(test):
        raise ValueError("M4 weekly: training and test files list different series")
    ids = list(train)
    horizon = 13
    if len(ids) != 359 or any(len(test[i]) != horizon for i in ids) or any(len(train[i]) < 2 for i in ids):
        raise ValueError("M4 weekly: expected 359 series with 13 test values each")
    if min(min(train[i]) for i in ids) <= 0 or min(min(test[i]) for i in ids) <= 0:
        raise ValueError("M4 weekly: a value is not positive")
    return canonical_json({"competition": "M4", "subset": "Weekly", "frequency": 1, "horizon": horizon, "ids": ids,
                           "train": [train[i] for i in ids], "test": [test[i] for i in ids]})


BUILDERS = {"copy": build_copy, "unxz": build_unxz, "sampl6_logp": build_sampl6_logp, "sampl7_logp": build_sampl7_logp,
            "m4_weekly": build_m4_weekly}


# ---------------------------------------------------------------- driver

def prepare(check_only=False, pin=False):
    lock = json.loads(LOCK.read_text())
    sources = {s["name"]: s for s in lock["sources"]}
    report, blobs = [], {}

    def blob(name):
        if name not in blobs:
            blobs[name] = source_bytes(sources[name], check_only, pin)
            if pin and blobs[name] is not None:
                sources[name].update(sha256=digest(blobs[name]), size_bytes=len(blobs[name]))
        return blobs[name]

    for entry in lock["files"]:
        path = DATA / entry["path"]
        if path.is_file() and not pin:
            data = path.read_bytes()
            if len(data) == entry.get("size_bytes") and digest(data) == entry.get("sha256"):
                report.append({"path": entry["path"], "state": "verified"})
                continue
        inputs = [blob(name) for name in entry["built_from"]]
        if any(b is None for b in inputs):
            report.append({"path": entry["path"], "state": "missing"})
            continue
        payload = BUILDERS[entry["builder"]](inputs)
        if pin:
            entry.update(sha256=digest(payload), size_bytes=len(payload))
        elif len(payload) != entry.get("size_bytes") or digest(payload) != entry.get("sha256"):
            raise ValueError(f"{entry['path']}: the built file does not match the locked size/SHA-256")
        write_atomic(path, payload)
        report.append({"path": entry["path"], "state": "built_verified" if not pin else "built_pinned"})
    if pin:
        LOCK.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify the prepared files without downloading")
    parser.add_argument("--pin", action="store_true", help="record the digests of the downloaded sources and built files in the lock")
    args = parser.parse_args()
    report = prepare(check_only=args.check, pin=args.pin)
    print(json.dumps(report, indent=2))
    return 1 if any(row["state"] == "missing" for row in report) else 0


if __name__ == "__main__":
    sys.exit(main())
