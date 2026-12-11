#!/usr/bin/env python3
"""Reference scores of the kaggle-<slug> community tasks, recomputed from pinned copies of Kaggle's final leaderboards.

Kaggle's leaderboards cannot be read without an account. Two public repositories store them: MLE-bench
(openai/mle-bench, mlebench/competitions/<slug>/leaderboard.csv, column ``score``) and MLE-Dojo
(MLE-Dojo/MLE-Dojo, mledojo/competitions/<slug>/info/private_leaderboard.csv, columns ``rank,score``).
catalog/kaggle-data-lock.json pins one file per task (role 'reference': commit in the URL, SHA-256, size).

The thresholds follow MLE-bench's medal rule (mlebench/grade_helpers.py, ``Grader.rank_score``, at 507f92e1),
which restates kaggle.com/progression for a leaderboard of n teams sorted best first:

    n < 100          gold: position max(1, int(0.1 n))   silver: max(1, int(0.2 n))   bronze: max(1, int(0.4 n))
    100 <= n < 250   gold: position 10                   silver: max(1, int(0.2 n))   bronze: max(1, int(0.4 n))
    250 <= n < 1000  gold: position 10 + int(0.002 n)    silver: position 50          bronze: position 100
    n >= 1000        gold: position 10 + int(0.002 n)    silver: max(1, int(0.05 n))  bronze: max(1, int(0.1 n))

and ``median`` is the median of all scores; the direction is lower-is-better when the first score is below
the last one. A candidate "has" a medal when its score is at least as good as the threshold.

    python3 scripts/kaggle_leaderboards.py            # print the thresholds of every pinned leaderboard
    python3 scripts/kaggle_leaderboards.py --check    # also compare with state_of_the_art in catalog/community.json

Files are cached under kaggle-raw/<source id>/ of the task cache (the raw cache of scripts/prepare_kaggle.py) and are
verified by size and SHA-256 on every use. Nothing here is read by an evaluator: reference scores live in
the task manifests only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import statistics
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "catalog" / "kaggle-data-lock.json"
COMMUNITY = ROOT / "catalog" / "community.json"
USER_AGENT = {"User-Agent": "pinned-data-fetch/1"}
KEYS = ("teams", "lower_is_better", "best", "gold", "silver", "bronze", "median")


def read_scores(payload):
    """Scores of a leaderboard file in file order (both stored formats have a ``score`` column)."""
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8"))))
    if not rows or "score" not in rows[0]:
        raise ValueError("leaderboard file has no score column")
    return [float(row["score"]) for row in rows]


def thresholds(scores):
    """MLE-bench's medal thresholds for a leaderboard given best first (see the module docstring)."""
    n = len(scores)
    if n < 1:
        raise ValueError("empty leaderboard")
    lower_is_better = scores[0] < scores[-1]
    ordered = sorted(scores, reverse=not lower_is_better)
    if ordered != list(scores):
        raise ValueError("leaderboard is not sorted best first")

    def at(position):
        return scores[position - 1]
    if n < 100:
        gold, silver, bronze = at(max(1, int(n * 0.1))), at(max(1, int(n * 0.2))), at(max(1, int(n * 0.4)))
    elif n < 250:
        gold, silver, bronze = at(10), at(max(1, int(n * 0.2))), at(max(1, int(n * 0.4)))
    elif n < 1000:
        gold, silver, bronze = at(10 + int(n * 0.002)), at(50), at(100)
    else:
        gold, silver, bronze = at(10 + int(n * 0.002)), at(max(1, int(n * 0.05))), at(max(1, int(n * 0.1)))
    return {"teams": n, "lower_is_better": lower_is_better, "best": scores[0], "gold": gold, "silver": silver, "bronze": bronze,
            "median": statistics.median(scores)}


def fetch(source, cache):
    """Bytes of one pinned leaderboard, from the cache or its URL, verified against the lock."""
    target = Path(cache) / source["id"] / source["filename"]
    if target.is_file():
        payload = target.read_bytes()
    else:
        request = urllib.request.Request(source["url"], headers=USER_AGENT)
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = response.read()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    if digest != source["sha256"] or len(payload) != source["size"]:
        raise RuntimeError(f"{source['id']}: SHA-256/size mismatch ({digest}, {len(payload)} bytes); the pinned file changed")
    return payload


def recorded(root=ROOT):
    """Task key of the lock (champs, ...) -> the leaderboard record stored in its manifest."""
    data = json.loads((Path(root) / "catalog" / "community.json").read_text())
    tasks = list(data.get("tasks", [])) + [t for c in data.get("collections", []) for t in c["tasks"]]
    return {t["state_of_the_art"]["leaderboard"]["lock_source"]: t for t in tasks
            if (t.get("state_of_the_art") or {}).get("leaderboard")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="compare with the values recorded in catalog/community.json")
    parser.add_argument("--cache", default=None, help="directory of cached leaderboard files (default: kaggle-raw of the task cache)")
    args = parser.parse_args(argv)
    sys.path.insert(0, str(ROOT / "suite" / "_lib"))
    from autoresearch_suite import kaggle_data
    cache = Path(args.cache) if args.cache else kaggle_data.raw_cache_dir()
    lock = json.loads(LOCK.read_text())
    boards = [s for s in lock["sources"] if s.get("role") == "reference"]
    manifests = recorded() if args.check else {}
    problems = []
    for source in boards:
        values = thresholds(read_scores(fetch(source, cache)))
        print(source["id"], json.dumps(values))
        if args.check:
            task = manifests.get(source["id"])
            if task is None:
                problems.append(f"{source['id']}: no task manifest refers to this leaderboard")
                continue
            state = task["state_of_the_art"]
            stored = {key: state["leaderboard"].get(key) for key in KEYS}
            if stored != values:
                problems.append(f"{task['id']}: recorded thresholds {stored} differ from the pinned leaderboard {values}")
            if state.get("value") != values["best"]:
                problems.append(f"{task['id']}: state_of_the_art.value {state.get('value')} is not the best leaderboard score {values['best']}")
            if state["leaderboard"].get("sha256") != source["sha256"]:
                problems.append(f"{task['id']}: recorded leaderboard SHA-256 differs from the lock")
    if args.check:
        missing = sorted(set(manifests) - {s["id"] for s in boards})
        problems += [f"{manifests[m]['id']}: leaderboard source {m} is not in the lock" for m in missing]
        print(json.dumps({"checked": len(boards), "problems": problems}, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
