"""Best-known records of the instance-level packages as reference anchors."""
from copy import deepcopy
import json
import math
from pathlib import Path

import pytest

from arena.reference_records import (RECORD_FAMILIES, RECORD_LOCATOR, RECORD_SUFFIX, is_record_anchor,
                                     record_anchor, record_value, score_definition)
from arena.references import get_references, summarize, validate_references
from arena.registry import RegistryError, get_catalog

SUITE = Path(__file__).resolve().parents[1] / "tasks" / "suite"


@pytest.fixture(scope="module")
def catalog():
    return get_catalog()


@pytest.fixture(scope="module")
def snapshot():
    return get_references()


@pytest.fixture(scope="module")
def record_packages(catalog):
    """Every package that states a record: a reviewed family whose problem definition has a best_known parameter.

    The family name alone is not enough: dga2d-maximum-cut is a generated-instance task of family "maxcut" without a record.
    """
    problems = {task["id"]: json.loads((SUITE / task["id"] / "problem.json").read_text(encoding="utf-8"))
                for task in catalog["tasks"] if task["family"] in RECORD_FAMILIES}
    return {task_id: problem for task_id, problem in problems.items() if "best_known" in problem["parameters"]}


def anchors(snapshot):
    return {row["task_id"]: [a for a in row["anchors"] if is_record_anchor(a)] for row in snapshot["tasks"]}


def test_every_stated_record_is_an_anchor_in_the_task_score(snapshot, record_packages):
    found = anchors(snapshot)
    stated = 0
    for task_id, problem in record_packages.items():
        best = problem["parameters"].get("best_known")
        if type(best) not in (int, float) or problem["family"] == "miplib":
            continue
        stated += 1
        (anchor,) = found[task_id]
        assert anchor["id"] == task_id + RECORD_SUFFIX and anchor["kind"] == "published_reference"
        assert anchor["value"] == best == anchor["record"]["listed_value"]
        assert anchor["direction"] == problem["direction"] and anchor["score_space"] == "raw_task_metric"
        assert anchor["source"]["path"] == f"suite/{task_id}/problem.json"
        assert anchor["source"]["locator"] == RECORD_LOCATOR
        assert anchor["record"]["maintained_as"] == RECORD_FAMILIES[problem["family"]]
        assert anchor["current_sota"] == "not_assessed" and anchor["automatic_comparison"] is False
    assert stated == 1019
    assert snapshot["summary"]["tasks_with_best_known_record"] == sum(bool(rows) for rows in found.values())
    assert set(task_id for task_id, rows in found.items() if rows) <= set(record_packages)
    assert len(record_packages) == 1301 and found["dga2d-maximum-cut"] == []


def test_record_evaluators_compare_candidates_with_the_record(record_packages):
    """The reason a record is a reference in the task's own score: the pinned evaluator compares with it."""
    for task_id, problem in record_packages.items():
        source = (SUITE / task_id / "evaluator.py").read_text(encoding="utf-8")
        assert "best_known" in source and "beats_best_known" in source, task_id
        assert repr(problem["parameters"]["best_known"]) in source, task_id


def test_instances_without_a_readable_record_have_no_anchor(snapshot, record_packages):
    found = anchors(snapshot)
    rows = {row["task_id"]: row for row in snapshot["tasks"]}
    unread = [task_id for task_id, problem in record_packages.items() if problem["parameters"].get("best_known") is None]
    assert len(unread) == 76
    for task_id in unread:
        assert found[task_id] == []
        assert any("no best-known value" in note for note in rows[task_id]["evaluation"]["notes"])


def test_miplib_record_needs_the_recorded_objective_sense(snapshot, record_packages):
    found = anchors(snapshot)
    rows = {row["task_id"]: row for row in snapshot["tasks"]}
    for task_id, problem in record_packages.items():
        if problem["family"] != "miplib" or problem["parameters"]["best_known"] is None:
            continue
        if found[task_id]:
            (anchor,) = found[task_id]
            sense = anchor["record"]["objective_sense"]
            listed = anchor["record"]["listed_value"]
            assert anchor["value"] == (-listed if sense == "maximize" and listed != 0 else listed)
        else:
            assert any("model's own sense" in note for note in rows[task_id]["evaluation"]["notes"])


def test_record_value_is_stated_in_minimisation_form_for_miplib():
    problem = {"family": "miplib", "parameters": {"best_known": 42.5}}
    assert record_value(problem, None)[0] is None
    assert record_value(problem, {"objective_sense": "unknown"})[0] is None
    assert record_value(problem, {"objective_sense": "minimize"}) == (42.5, None)
    assert record_value(problem, {"objective_sense": "maximize"}) == (-42.5, None)
    zero = record_value({"family": "miplib", "parameters": {"best_known": 0.0}}, {"objective_sense": "maximize"})[0]
    assert zero == 0 and math.copysign(1.0, zero) == 1.0
    assert record_value({"family": "thomson", "parameters": {"best_known": 3.5}}, None) == (3.5, None)
    assert record_value({"family": "maxcut", "parameters": {"best_known": None}}, None)[0] is None
    assert record_value({"family": "sphere", "parameters": {"best_known": float("nan")}}, None)[0] is None


def test_score_definition_reads_the_package_contract():
    contract = "construct() -> points. Score: sum over all pairs of points of 1/(Euclidean distance), minimized."
    assert score_definition(contract) == "Sum over all pairs of points of 1/(Euclidean distance)"
    assert score_definition("f(). Score: number of comparators, minimized (the depth is not scored).") == "Number of comparators"
    with pytest.raises(ValueError):
        score_definition("f() -> x. The larger the better.")


def test_families_outside_the_reviewed_set_get_no_record_anchor():
    problem = {"family": "circle_packing_square", "direction": "maximize", "contract": "Score: x, maximized.",
               "parameters": {"best_known": 2.6}}
    assert record_anchor("some-task", problem, {}, None) == (None, None)


@pytest.mark.parametrize("mutation", ["value", "locator", "maintained", "listed"])
def test_tampered_record_anchor_is_rejected(snapshot, catalog, mutation):
    changed = deepcopy(snapshot)
    row = next(row for row in changed["tasks"] if row["task_id"] == "thomson-n10")
    anchor = next(a for a in row["anchors"] if is_record_anchor(a))
    if mutation == "value":
        anchor["value"] += 1.0
    elif mutation == "locator":
        anchor["source"]["locator"] = "#/parameters/published"
    elif mutation == "maintained":
        anchor["record"]["maintained_as"] = "leaderboard"
    else:
        anchor["record"]["listed_value"] = None
    changed["summary"] = summarize(changed["tasks"])
    with pytest.raises(RegistryError):
        validate_references(changed, catalog)
