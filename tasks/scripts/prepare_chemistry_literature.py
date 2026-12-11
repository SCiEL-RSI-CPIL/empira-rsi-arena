#!/usr/bin/env python3
"""Download the pinned public data of the chemistry-literature collection and derive the evaluator files.

Every raw source listed in catalog/chemistry_literature-data-lock.json is fetched from its
pinned URL (GitHub files at fixed commits, one Zenodo record file), verified by size and
SHA-256 and cached. The derived files (suite/_lib/autoresearch_suite/chemlit_sources.py)
are written to data/chemistry_literature of the task cache (ARENA_TASK_CACHE_DIR, default
~/.cache/empira/tasks), outside the task library, and verified against the lock. The
repository does not redistribute any of these files; evaluators read the prepared files
and never use the network. Downloads are parsed as text, never executed. Needs RDKit
(molecule identity for the fixed splits) besides the standard library.

    python3 scripts/prepare_chemistry_literature.py                   # fetch, derive, verify
    python3 scripts/prepare_chemistry_literature.py --only freesolv   # derived files whose path contains "freesolv"
    python3 scripts/prepare_chemistry_literature.py --update-lock     # maintainers: record new hashes

The raw downloads go to chemistry-literature-raw of the task cache, or to the directory
named by --raw-cache or the environment variable ARTASK_CHEMLIT_RAW.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))
from arena_task_paths import cache_path, data_root  # noqa: E402
from autoresearch_suite import chemlit_sources  # noqa: E402

LOCK = ROOT / "catalog" / "chemistry_literature-data-lock.json"
RAW = cache_path("chemistry-literature-raw")
OUT = data_root() / "chemistry_literature"
USER_AGENT = "pinned-data-fetch/1"


def sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def fetch(source, update, raw):
    """Return the verified payload of one raw source (cached in the raw directory)."""
    cached = raw / source["id"]
    payload = cached.read_bytes() if cached.is_file() else None
    if payload is None or (not update and sha256(payload) != source.get("sha256")):
        request = urllib.request.Request(source["url"], headers={"User-Agent": USER_AGENT})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    payload = response.read()
                break
            except OSError as error:
                if attempt == 3:
                    raise RuntimeError(f"download failed for {source['id']}: {error}") from error
                time.sleep(5 * (attempt + 1))
    if update:
        source.update(sha256=sha256(payload), size=len(payload))
    elif sha256(payload) != source.get("sha256") or len(payload) != source.get("size"):
        raise RuntimeError(f"{source['id']}: SHA-256 {sha256(payload)} or size {len(payload)} differs from the lock; the pinned file changed")
    raw.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(payload)
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default="", help="substring of derived file paths to prepare")
    parser.add_argument("--update-lock", action="store_true", help="record hashes of the current downloads")
    parser.add_argument("--raw-cache", default=os.environ.get("ARTASK_CHEMLIT_RAW") or str(RAW), help="directory of the raw downloads")
    args = parser.parse_args()
    raw = Path(args.raw_cache).expanduser().resolve()
    lock = json.loads(LOCK.read_text())
    sources = {s["id"]: s for s in lock["sources"]}
    derived = {d["path"]: d for d in lock["derived"]}
    mismatch = set(derived) ^ set(chemlit_sources.DERIVERS)
    if mismatch:
        raise SystemExit(f"lock and derivations disagree: {sorted(mismatch)}")
    report = []
    for path, entry in derived.items():
        if args.only not in path:
            continue
        needed, derive = chemlit_sources.DERIVERS[path]
        if sorted(needed) != sorted(entry["sources"]):
            raise SystemExit(f"{path}: lock lists sources {entry['sources']}, deriver needs {list(needed)}")
        payloads = {sid: fetch(sources[sid], args.update_lock, raw) for sid in needed}
        data = derive(payloads)
        if args.update_lock:
            entry.update(sha256=sha256(data), size=len(data))
        elif sha256(data) != entry.get("sha256"):
            raise SystemExit(f"{path}: derived SHA-256 {sha256(data)} does not match the lock")
        target = OUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        report.append({"file": path, "sha256": sha256(data), "bytes": len(data), "sources": list(needed)})
    if args.update_lock:
        LOCK.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    receipt = OUT / "receipt.json"
    previous = json.loads(receipt.read_text())["files"] if receipt.is_file() else []
    merged = {row["file"]: row for row in previous}
    merged.update({row["file"]: row for row in report})
    receipt.write_text(json.dumps({"lock": str(LOCK.relative_to(ROOT)), "files": [merged[k] for k in sorted(merged)]}, indent=2) + "\n")
    print(json.dumps({"prepared": len(report), "directory": "data/chemistry_literature of the task cache"}))


if __name__ == "__main__":
    main()
