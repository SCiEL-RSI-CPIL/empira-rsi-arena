"""Pinned instance and held-out files of the competition tasks (catalog/science/competitions.json).

Every file is written by scripts/prepare_competitions.py into
data/competitions/ of the task cache (arena_task_paths: ARENA_TASK_CACHE_DIR, default ~/.cache/empira/tasks),
outside the task library, from a source pinned in
catalog/competitions-data-lock.json, and every evaluator names the SHA-256 it
expects: a file with another digest is refused. Nothing here downloads
anything, and the organisers' best solutions are never stored in this
directory (the record replays keep them in human-results/ of the task cache,
outside data/). Keep that cache off a machine that evaluates candidates: the
construction tasks call the candidate in the evaluator's process, which can
read any file the evaluator can.
"""
from __future__ import annotations

import hashlib
import json

from arena_task_paths import data_root


def data_dir():
    return data_root() / "competitions"


def read_pinned(name, sha256):
    """Bytes of one prepared file after checking its digest."""
    path = data_dir() / name
    if not path.is_file():
        raise FileNotFoundError(f"missing prepared data file {path}; run python3 scripts/prepare_competitions.py")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != sha256:
        raise ValueError(f"{path.name} has SHA-256 {digest}, expected {sha256}")
    return raw


def load_json(name, sha256):
    return json.loads(read_pinned(name, sha256).decode("utf-8"))


def load_text(name, sha256):
    return read_pinned(name, sha256).decode("ascii")
