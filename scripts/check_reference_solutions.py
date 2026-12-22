#!/usr/bin/env python3
"""Check the computed and run reference scores in tasks/validation/state-of-the-art-references.json.

Every reference whose basis is not a published value or theorem is either replayed or stated in the
task itself (tasks/validation/reference-solution-checks.json):
  replayed        a shipped candidate (tasks/validation/reference-solutions/<task>.py) that reaches the
                  reference under the task's evaluator; the receipt pins both digests and the score;
  stated_in_task  the value as the task's own problem.json states it (a stored optimum with its proof,
                  or a reference measured when the task was built), with a JSON pointer to it.
Without arguments the receipt is checked offline. --replay re-runs the candidates through the task
evaluators and compares the scores; --write records fresh scores and digests after a replay.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks"
RECEIPT = "validation/reference-solution-checks.json"
REFERENCES = "validation/state-of-the-art-references.json"
PUBLISHED = ("published_value", "published_theorem")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resolve(document, pointer):
    for part in pointer.strip("/").split("/"):
        document = document[int(part)] if isinstance(document, list) else document[part]
    return document


def close(found, expected, tolerance):
    if found == expected:
        return True
    numbers = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (found, expected))
    return numbers and abs(found - expected) <= tolerance * max(1.0, abs(expected))


def load(root):
    receipt = json.loads((root / RECEIPT).read_text(encoding="utf-8"))
    rows = json.loads((root / REFERENCES).read_text(encoding="utf-8"))["tasks"]
    return receipt, {row["task_id"]: row for row in rows}


def check(root=TASKS):
    root = Path(root)
    receipt, references = load(root)
    failures = []
    computed = {task for task, row in references.items() if row["basis"] not in PUBLISHED}
    replayed, stated = receipt["replayed"], receipt["stated_in_task"]
    for task in sorted(set(replayed) & set(stated)):
        failures.append(f"{task}: listed as both replayed and stated in the task")
    for task in sorted(computed - set(replayed) - set(stated)):
        failures.append(f"{task}: computed reference has no replay or task statement")
    for task in sorted((set(replayed) | set(stated)) - computed):
        failures.append(f"{task}: receipt entry without a computed reference")
    for task, record in sorted(replayed.items()):
        reference = references.get(task)
        if reference is None:
            continue
        if (record["basis"], record["value"]) != (reference["basis"], reference["value"]):
            failures.append(f"{task}: basis or value differs from {REFERENCES}")
        candidate = root / record["candidate"]
        if not candidate.is_file() or candidate.parent != root / "validation/reference-solutions":
            failures.append(f"{task}: candidate {record['candidate']} is missing")
        elif sha256(candidate) != record["candidate_sha256"]:
            failures.append(f"{task}: candidate digest differs from the receipt")
        evaluator = root / "suite" / task / "evaluator.py"
        if not evaluator.is_file() or sha256(evaluator) != record["evaluator_sha256"]:
            failures.append(f"{task}: evaluator changed since the replay; run --replay --write")
        if not close(record["score"], reference["value"], record["tolerance"]):
            failures.append(f"{task}: replayed score {record['score']} does not reach {reference['value']}")
        for script in record.get("generated_by", []):
            if not (root / script).is_file():
                failures.append(f"{task}: generating script {script} is missing")
    for task, record in sorted(stated.items()):
        reference = references.get(task)
        if reference is None:
            continue
        if (record["basis"], record["value"]) != (reference["basis"], reference["value"]):
            failures.append(f"{task}: basis or value differs from {REFERENCES}")
        path, _, pointer = record["locator"].partition("#")
        if not path.startswith(f"suite/{task}/"):
            failures.append(f"{task}: locator must point into the task's own package")
            continue
        try:
            found = resolve(json.loads((root / path).read_text(encoding="utf-8")), pointer)
        except (OSError, KeyError, IndexError, ValueError):
            failures.append(f"{task}: locator {record['locator']} does not resolve")
            continue
        if "stated_as" in record:
            text = record["stated_as"]
            if not isinstance(found, str) or text not in found:
                failures.append(f"{task}: {record['locator']} no longer states {text}")
            elif not close(float(text), reference["value"], 0.5 * 10 ** -(len(text.partition(".")[2]))):
                failures.append(f"{task}: stated {text} does not round from {reference['value']}")
        elif not close(found, reference["value"], 1e-12):
            failures.append(f"{task}: {record['locator']} holds {found}, not {reference['value']}")
    return failures


def evaluate(root, task, candidate, python, timeout):
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), str(ROOT / "tasks/src")]
                                                + ([environment["PYTHONPATH"]] if environment.get("PYTHONPATH") else []))
    command = [python, "-m", "autoresearch_tasks.cli", "--root", str(root), "evaluate", task,
               "--candidate", str(candidate), "--timeout", str(timeout)]
    output = subprocess.run(command, capture_output=True, text=True, env=environment, timeout=timeout + 60)
    try:
        return json.loads(output.stdout)
    except ValueError:
        return {"status": "failed", "score": None, "error": (output.stderr or output.stdout)[-300:]}


def replay(root, tasks, python, timeout, write):
    receipt, _ = load(root)
    failures = []
    for task in tasks or sorted(receipt["replayed"]):
        record = receipt["replayed"][task]
        result = evaluate(root, task, root / record["candidate"], python, timeout)
        score = result.get("score")
        ok = result.get("status") == "completed" and close(score, record["value"], record["tolerance"])
        print(f"{task}\t{result.get('status')}\t{score}\t{'ok' if ok else result.get('error') or 'differs'}", flush=True)
        if not ok:
            failures.append(task)
        elif write:
            record.update(score=score, candidate_sha256=result["candidate_sha256"],
                          evaluator_sha256=result["evaluator_sha256"])
    if write and not failures:
        (root / RECEIPT).write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return failures


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tasks", nargs="*", help="replay only these tasks")
    parser.add_argument("--replay", action="store_true", help="re-run the candidates through the evaluators")
    parser.add_argument("--write", action="store_true", help="with --replay, record the fresh scores and digests")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--timeout", type=float, default=1800)
    args = parser.parse_args(argv)
    failures = replay(TASKS, args.tasks, args.python, args.timeout, args.write) if args.replay else check()
    for failure in failures:
        print(failure, file=sys.stderr)
    print("reference solutions:", "FAILED" if failures else "OK")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
