"""Best-known records of the instance-level packages as reference anchors."""
from copy import deepcopy
import json
import math
from pathlib import Path

import pytest

from arena.reference_records import (COMPETITION_FAMILIES, OTHER_PROTOCOL_NOTE, RECORD_FAMILIES, RECORD_LABELS, RECORD_LOCATOR,
                                     RECORD_SUFFIX, STATE_KINDS, STATE_LOCATOR, STATE_SUFFIX, has_state_of_the_art,
                                     is_record_anchor, is_state_anchor, other_protocol_value, record_anchor, record_value,
                                     same_protocol_published_value, score_definition)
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
        assert anchor["label"] == RECORD_LABELS[anchor["record"]["maintained_as"]]
        assert anchor["current_sota"] == "not_assessed" and anchor["automatic_comparison"] is False
    assert stated == 1097
    assert snapshot["summary"]["tasks_with_best_known_record"] == sum(bool(rows) for rows in found.values())
    assert set(task_id for task_id, rows in found.items() if rows) <= set(record_packages)
    assert len(record_packages) == 1304 and found["dga2d-maximum-cut"] == []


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
    # The five MIPLIB instances without a published solution are withdrawn; nucorsav's solution was replayed.
    assert unread == []
    for task_id in unread:
        assert found[task_id] == []
        assert any("no best-known value" in note for note in rows[task_id]["evaluation"]["notes"])


def test_max_cut_records_are_the_replayed_cuts_of_the_receipt(snapshot, record_packages):
    """Every G-set package states the cut that a published solution gives on its instance file."""
    receipt = json.loads((SUITE.parent / "validation" / "gset-record-checks.json").read_text(encoding="utf-8"))
    records = receipt["records"]
    found = anchors(snapshot)
    packages = {task_id: problem for task_id, problem in record_packages.items() if task_id.startswith("gset-maxcut-")}
    assert set(packages) == set(records) and len(records) == 71
    optimal = set()
    for task_id, problem in packages.items():
        record, best = records[task_id], problem["parameters"]["best_known"]
        assert type(best) is int and best == record["best_known"] and problem["parameters"]["instance"] == record["instance"]
        (anchor,) = found[task_id]
        assert anchor["value"] == best and anchor["record"]["package_note"] == problem["notes"][0]
        assert f"Best known cut {best}, " in problem["notes"][0] and "replayed" in problem["notes"][0]
        replayed = [replay for replay in record["replays"] if replay["cut"] == best]
        assert replayed and max(replay["cut"] for replay in record["replays"]) == best
        for replay in replayed:
            assert len(replay["sha256"]) == 64 and set(replay["sha256"]) <= set("0123456789abcdef")
            assert replay["sha256_of"] in receipt["digest_kinds"] and replay["published_at"]
        assert record["kind"] in ("optimum", "best_known")
        if record["kind"] == "optimum":
            optimal.add(task_id)
            assert record["upper_bound"] == best and record["optimality_evidence"]
            assert "proven optimal according to" in problem["notes"][0] and "cannot be improved" in problem["notes"][0]
        else:
            assert "not proven optimal" in problem["notes"][0] and not record["optimality_evidence"]
            assert record["upper_bound"] is None or record["upper_bound"] > best
    assert len(optimal) == 17 == receipt["summary"]["optimum"]
    assert {"gset-maxcut-g72", "gset-maxcut-g77", "gset-maxcut-g81"} <= optimal and "gset-maxcut-g63" not in optimal
    assert packages["gset-maxcut-g63"]["parameters"]["best_known"] == 27052
    assert packages["gset-maxcut-g23"]["parameters"]["best_known"] == 13344
    assert any("Two different graphs are called G23" in note for note in packages["gset-maxcut-g23"]["limitations"])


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


# The one task whose starting program already attains the recorded optimum (a yes/no witness task).
SEED_ATTAINS_REFERENCE = {"science-number-theory-powerful-consecutive-counterexample"}


def test_catalog_state_of_the_art_is_a_reference_where_no_other_value_is_published(snapshot, catalog):
    stated = 0
    for row in snapshot["tasks"]:
        problem = json.loads((SUITE / row["task_id"] / "problem.json").read_text(encoding="utf-8"))
        published = [a for a in row["anchors"] if a["kind"] == "published_reference"]
        state = [a for a in published if is_state_anchor(a)]
        if not has_state_of_the_art(problem):
            assert state == [], row["task_id"]
            continue
        assert len(published) == 1, row["task_id"]          # one published value per task, whatever its source
        if not state:
            continue                                         # the value is already carried by parameters.published
        stated += 1
        (anchor,) = state
        recorded = problem["state_of_the_art"]
        assert anchor["id"] == row["task_id"] + STATE_SUFFIX and anchor["source"]["locator"] == STATE_LOCATOR
        assert anchor["value"] == recorded["value"] and anchor["record"]["state_kind"] == recorded["kind"]
        assert anchor["label"] == STATE_KINDS[recorded["kind"]][0] and anchor["direction"] == problem["direction"]
        assert anchor["primary_sources"] == recorded["sources"] and anchor["primary_sources"]
    assert stated == 170 == snapshot["summary"]["tasks_with_catalog_state_of_the_art"]


def test_no_recorded_seed_is_better_than_the_catalog_reference(snapshot):
    """Evidence that the reference lives in the task's own score: no executed seed beats it."""
    compared = 0
    for row in snapshot["tasks"]:
        state = next((a for a in row["anchors"] if is_state_anchor(a)), None)
        seed = next((a for a in row["anchors"] if a["kind"] == "recorded_seed_baseline"), None)
        if state is None or seed is None:
            continue
        compared += 1
        if row["task_id"] in SEED_ATTAINS_REFERENCE:
            assert seed["value"] == state["value"]
            continue
        worse = seed["value"] > state["value"] if row["direction"] == "minimize" else seed["value"] < state["value"]
        assert worse, f"{row['task_id']}: seed {seed['value']} against reference {state['value']}"
    assert compared == 170


@pytest.mark.parametrize("mutation", ["kind", "value"])
def test_tampered_state_of_the_art_anchor_is_rejected(snapshot, catalog, mutation):
    changed = deepcopy(snapshot)
    row = next(row for row in changed["tasks"] if row["task_id"] == "science-acyclic-vertex-coloring")
    anchor = next(a for a in row["anchors"] if is_state_anchor(a))
    if mutation == "kind":
        anchor["record"]["state_kind"] = "none"
    else:
        anchor["record"]["listed_value"] = anchor["value"] + 1
    changed["summary"] = summarize(changed["tasks"])
    with pytest.raises(RegistryError):
        validate_references(changed, catalog)


def problem_of(task_id):
    return json.loads((SUITE / task_id / "problem.json").read_text(encoding="utf-8"))


def test_competition_records_are_the_best_published_result_of_the_competition(snapshot, record_packages):
    """parameters.best_known of a competition package is the best result in the organisers' standings or solutions."""
    found = anchors(snapshot)
    packages = {task_id: problem for task_id, problem in record_packages.items() if problem["family"] in COMPETITION_FAMILIES}
    assert len(packages) == 8 and {RECORD_FAMILIES[family] for family in COMPETITION_FAMILIES} == {"competition"}
    for task_id, problem in packages.items():
        (anchor,) = found[task_id]
        state, best = problem["state_of_the_art"], problem["parameters"]["best_known"]
        assert anchor["label"] == RECORD_LABELS["competition"] == "Best result in the competition's published standings or solution collection"
        assert anchor["value"] == best == state["value"] and state["kind"] == "best_known"
        assert anchor["record"]["maintained_as"] == "competition" and anchor["record"]["as_of"] == state["as_of"]
        assert anchor["primary_sources"] == state["sources"] and all(source["locator"] for source in state["sources"])
        assert anchor["record"]["package_note"] == problem["notes"][0]
        assert anchor["evaluation"] == {"case_count": None, "case_count_kind": "not_recorded"}
        assert anchor["record"].get("proven_bound") == problem["parameters"].get("lower_bound")
        assert not any(is_state_anchor(a) for a in next(row for row in snapshot["tasks"] if row["task_id"] == task_id)["anchors"])
    # Seven of the eight values were replayed with the task's evaluator from the organisers' published solution.
    receipt = json.loads((SUITE.parent / "validation" / "human-results" / "competitions.json").read_text(encoding="utf-8"))["tasks"]
    assert set(receipt) == set(packages)
    replayed = {task_id for task_id, item in receipt.items() if item["reproduction"]["status"] == "reproduced"}
    assert len(replayed) == 7 and set(packages) - replayed == {"competition-pace-2018-steiner-tree-095"}
    for task_id in replayed:
        assert abs(receipt[task_id]["reproduction"]["evaluator_score"] - packages[task_id]["parameters"]["best_known"]) <= 1e-9


def test_competition_record_must_agree_with_the_catalog_record():
    problem = deepcopy(problem_of("competition-azspcs-topswops-97"))
    assert record_anchor("competition-azspcs-topswops-97", problem, {}, None)[0]["value"] == 15008
    problem["state_of_the_art"]["value"] += 1
    with pytest.raises(ValueError, match="Competition record differs"):
        record_anchor("competition-azspcs-topswops-97", problem, {}, None)


def test_published_value_is_a_reference_only_under_the_task_protocol(snapshot):
    """A published value is an anchor when the record says it was obtained under this task's protocol; else it is a note."""
    rows = {row["task_id"]: row for row in snapshot["tasks"]}
    recorded = {task_id: problem for task_id, problem in ((task_id, problem_of(task_id)) for task_id in rows)
                if (problem.get("state_of_the_art") or {}).get("kind") == "published_value"}
    anchored = {task_id for task_id in recorded if any(is_state_anchor(a) for a in rows[task_id]["anchors"])}
    assert len(recorded) == 11
    assert anchored == {"science-chemlit-freesolv-hydration-free-energy", "science-physchem-polymer-glass-transition"}
    for task_id, problem in recorded.items():
        state = problem["state_of_the_art"]
        assert (task_id in anchored) == same_protocol_published_value(problem) == has_state_of_the_art(problem)
        if task_id in anchored:
            (anchor,) = [a for a in rows[task_id]["anchors"] if is_state_anchor(a)]
            assert anchor["label"] == "Published value under this task's protocol" and anchor["value"] == state["value"]
            assert anchor["record"] == {"maintained_as": "catalog_record", "listed_value": state["value"],
                                        "state_kind": "published_value", "as_of": state["as_of"], "protocol_identical": True}
            assert problem["labels"]["reference"] == "published_value" and problem["protocol"] == "recreated_verified"
        else:
            assert other_protocol_value(problem)
            assert not any(a["kind"] == "published_reference" for a in rows[task_id]["anchors"])
            assert OTHER_PROTOCOL_NOTE in rows[task_id]["evaluation"]["notes"]
    # The ESOL value is this library's protocol-identical recomputation of a published equation's estimates. No
    # publication states it and the task has no recorded reference check (label none), so it is not an anchor.
    esol = recorded["science-chemlit-esol-aqueous-solubility"]
    entry = next(entry for entry in esol["state_of_the_art"]["references"] if entry["value"] == esol["state_of_the_art"]["value"])
    assert entry["protocol_identical"] is True and entry["origin"] == "recomputed_from_source_data"
    assert esol["labels"]["reference"] == "none" and "protocol_identical" not in esol["state_of_the_art"]
    # A Kaggle leaderboard was computed on the competition's hidden test set without this task's budget.
    kaggle = [task_id for task_id in recorded if task_id.startswith("kaggle-")]
    assert len(kaggle) == 4 and not set(kaggle) & anchored
    for task_id in kaggle:
        assert recorded[task_id]["labels"]["reference"] == "leaderboard" and "leaderboard" in recorded[task_id]["state_of_the_art"]


def test_protocol_identity_needs_the_flag_and_the_label():
    def problem(label, flag=None, entries=()):
        state = {"kind": "published_value", "value": 1.5, "references": list(entries)}
        if flag is not None:
            state["protocol_identical"] = flag
        return {"state_of_the_art": state, "labels": {"reference": label}}
    same, other = {"value": 1.5, "protocol_identical": True}, {"value": 0.9, "protocol_identical": True}
    assert same_protocol_published_value(problem("published_value", True))
    assert same_protocol_published_value(problem("published_value", None, [other, same]))
    assert not same_protocol_published_value(problem("published_value", False, [same]))      # the record's own flag decides
    assert not same_protocol_published_value(problem("published_value", None, [other]))       # another value's entry
    assert not same_protocol_published_value(problem("published_value"))
    assert not same_protocol_published_value(problem("none", True))                           # no recorded reference check
    assert not same_protocol_published_value(problem("leaderboard", None, [same]))
    assert not has_state_of_the_art(problem("none", True)) and other_protocol_value(problem("none", True))
    optimum = {"state_of_the_art": {"kind": "optimum", "value": 3}, "labels": {"reference": "none"}}
    assert has_state_of_the_art(optimum) and not other_protocol_value(optimum)


@pytest.mark.parametrize("mutation", ["unflagged_published_value", "flag_on_another_kind", "competition_as_table"])
def test_tampered_protocol_or_competition_anchor_is_rejected(snapshot, catalog, mutation):
    changed = deepcopy(snapshot)
    rows = {row["task_id"]: row for row in changed["tasks"]}
    if mutation == "unflagged_published_value":
        next(a for a in rows["science-physchem-polymer-glass-transition"]["anchors"] if is_state_anchor(a))["record"].pop("protocol_identical")
    elif mutation == "flag_on_another_kind":
        next(a for a in rows["science-acyclic-vertex-coloring"]["anchors"] if is_state_anchor(a))["record"]["protocol_identical"] = True
    else:
        next(a for a in rows["competition-m4-weekly"]["anchors"] if is_record_anchor(a))["record"]["maintained_as"] = "maintained_table"
    changed["summary"] = summarize(changed["tasks"])
    with pytest.raises(RegistryError):
        validate_references(changed, catalog)


def test_added_packages_carry_a_seed_baseline_bound_to_their_code(snapshot):
    report = json.loads((SUITE.parent / "validation" / "literature-competition-report.json").read_text(encoding="utf-8"))
    rows = {row["task_id"]: row for row in snapshot["tasks"]}
    assert len(report["tasks"]) == 21
    for index, recorded in enumerate(report["tasks"]):
        (seed,) = [a for a in rows[recorded["id"]]["anchors"] if a["kind"] == "recorded_seed_baseline"]
        assert seed["value"] == recorded["score"] == recorded["recorded_in_source"]["score"] and seed["validity"] is True
        assert seed["source"]["path"] == "validation/literature-competition-report.json" and seed["source"]["locator"] == f"#/tasks/{index}"
        identity = seed["execution_identity"]
        assert identity["source_execution"] is True and identity["fixture_only"] is False
        assert identity["evaluator_sha256"] == recorded["evaluator_sha256"] and identity["candidate_sha256"] == recorded["candidate_sha256"]
