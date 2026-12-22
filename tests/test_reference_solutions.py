import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_reference_solutions as checks  # noqa: E402


def copy_receipt(tmp_path):
    root = tmp_path / "tasks"
    (root / "validation").mkdir(parents=True)
    for name in (checks.RECEIPT, checks.REFERENCES):
        shutil.copy(ROOT / "tasks" / name, root / name)
    shutil.copytree(ROOT / "tasks/validation/reference-solutions", root / "validation/reference-solutions")
    shutil.copytree(ROOT / "tasks/scripts/reference_solutions", root / "scripts/reference_solutions")
    receipt = json.loads((root / checks.RECEIPT).read_text(encoding="utf-8"))
    for task in list(receipt["replayed"]) + list(receipt["stated_in_task"]):
        (root / "suite" / task).mkdir(parents=True)
        for name in ("evaluator.py", "problem.json"):
            shutil.copy(ROOT / "tasks/suite" / task / name, root / "suite" / task / name)
    return root, receipt


def test_every_computed_reference_is_replayed_or_stated_in_its_task():
    assert checks.check() == []


def test_receipt_detects_changed_candidates_values_and_locators(tmp_path):
    root, receipt = copy_receipt(tmp_path)
    task = "dga2d-maximum-cut"
    (root / receipt["replayed"][task]["candidate"]).write_text("def partition(adjacency):\n    return None\n")
    stated = "science-earth-mauna-loa-co2-forecast"
    receipt["stated_in_task"][stated]["stated_as"] = "0.709"
    receipt["replayed"]["reference-sat"]["score"] = 0.5
    (root / checks.RECEIPT).write_text(json.dumps(receipt))
    failures = "\n".join(checks.check(root))
    assert f"{task}: candidate digest differs" in failures
    assert f"{stated}: suite/{stated}/problem.json#" in failures
    assert "reference-sat: replayed score 0.5 does not reach 1.0" in failures


def test_fast_candidates_replay_through_their_evaluators():
    assert checks.replay(ROOT / "tasks", ["sciel-math-function-guessing-game", "lmx-onemax-binary-strings"],
                         sys.executable, 300, write=False) == []
