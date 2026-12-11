"""Best-known records of instance-level packages, read as inert reference anchors.

A package of these families states one record for its exact instance in
``problem.json`` (``parameters.best_known``). Its pinned evaluator compares every
candidate with that value in the task's own score (``beats_best_known``), so the
record is a reference in the raw task metric. Nothing here executes task code.
"""
from __future__ import annotations

import math
import re

# How the record of a family is maintained. A leaderboard value was measured by its
# submitters under the benchmark's protocol; a table value belongs to one construction;
# a literature value has no maintained table and is the best cut found in the papers read,
# replayed from a published solution (the G-set graphs).
RECORD_FAMILIES = {
    "admet": "leaderboard", "matbench": "leaderboard",
    "cvrp": "maintained_table", "dnacode": "maintained_table", "epfl": "maintained_table",
    "jssp": "maintained_table", "maxcut": "literature", "miplib": "maintained_table",
    "qap": "maintained_table", "snake": "maintained_table", "sortnet": "maintained_table",
    "sphere": "maintained_table", "thomson": "maintained_table",
}
RECORD_LABELS = {
    "leaderboard": "Best value on the benchmark's public leaderboard",
    "maintained_table": "Best-known value in the maintained public record",
    "literature": "Best-known value in the literature, replayed from a published solution",
}
RECORD_LOCATOR = "#/parameters/best_known"
RECORD_SUFFIX = ":best-known"
OBJECTIVE_SENSES = {"minimize", "maximize"}
# The reviewed reference value of a catalog record (problem.json, state_of_the_art), by its kind.
STATE_LOCATOR = "#/state_of_the_art/value"
STATE_SUFFIX = ":state-of-the-art"
STATE_KINDS = {
    "optimum": ("Proven optimum recorded for this task",
                "Recorded as the optimum of this finite task; the proof is cited or computed in the task library and is not re-proved here."),
    "best_known": ("Best-known value recorded for this task", "Best known is not proven optimal."),
    "conjectured_optimum": ("Conjectured optimum recorded for this task", "The value is conjectured to be optimal; it is not proven."),
}
_SCORE = re.compile(r"Score: (.+?), (?:minimized|maximized)")


def is_record_anchor(anchor: dict) -> bool:
    return str(anchor.get("id", "")).endswith(RECORD_SUFFIX)


def is_state_anchor(anchor: dict) -> bool:
    return str(anchor.get("id", "")).endswith(STATE_SUFFIX)


def has_state_of_the_art(problem: dict) -> bool:
    state = problem.get("state_of_the_art") or {}
    value = state.get("value")
    return state.get("kind") in STATE_KINDS and type(value) in (int, float) and math.isfinite(value)


def state_of_the_art_anchor(task_id: str, problem: dict, source: dict) -> dict:
    """A published-reference anchor for the reference value the catalog record states for this task."""
    state = problem["state_of_the_art"]
    label, caveat = STATE_KINDS[state["kind"]]
    return {
        "id": task_id + STATE_SUFFIX, "label": label,
        "kind": "published_reference", "value": state["value"],
        "metric": "score", "metric_label": "Task score as the package contract defines it", "score_space": "raw_task_metric",
        "direction": problem["direction"], "status": "source_reference",
        "scope": "The reviewed reference value of this task's catalog record, with its justification in the "
                 "record's statement; not a claim about today's world best.",
        "comparison": "same_task_protocol_reference", "automatic_comparison": False,
        "reproduction": "not_recorded", "current_sota": "not_assessed", "validity": None,
        "source": source, "primary_sources": state.get("sources", []),
        "evaluation": {"case_count": None, "case_count_kind": "not_recorded"},
        "record": {"maintained_as": "catalog_record", "listed_value": state["value"], "state_kind": state["kind"],
                   "as_of": state.get("as_of")},
        "notes": [caveat,
                  "No recorded seed score is better than this value in the task's direction; the registry tests "
                  "check that, and the prize collections' own tests compare their seeds with it.",
                  "Compare only on this exact task and evaluator."],
    }


def score_definition(contract: str) -> str:
    """The package's own definition of its score, used as the metric label."""
    match = _SCORE.search(contract)
    if match is None:
        raise ValueError("Record package contract does not define its score in the reviewed form")
    text = match[1].strip()
    return text[0].upper() + text[1:]


def record_value(problem: dict, facts: dict | None) -> tuple[float | int | None, str | None]:
    """The record in the task's score, or None with the reason it cannot be stated."""
    best = problem.get("parameters", {}).get("best_known")
    if type(best) not in (int, float) or not math.isfinite(best):
        return None, "The package records no best-known value for this instance."
    if problem["family"] != "miplib":
        return best, None
    # MIPLIB lists the objective in the model's own sense; the task scores the minimisation form.
    sense = (facts or {}).get("objective_sense")
    if sense not in OBJECTIVE_SENSES:
        return None, ("The listed objective is in the model's own sense and no recorded execution states that sense, "
                      "so the record is not placed in the task's minimisation-form score.")
    return (-best if sense == "maximize" and best != 0 else best), None


def record_anchor(task_id: str, problem: dict, source: dict, facts: dict | None) -> tuple[dict | None, str | None]:
    """A published-reference anchor for the package's record, or None with an evaluation note."""
    family = problem.get("family")
    if family not in RECORD_FAMILIES or "best_known" not in problem.get("parameters", {}):
        return None, None
    value, reason = record_value(problem, facts)
    if value is None:
        return None, reason
    maintained = RECORD_FAMILIES[family]
    notes = ["The pinned evaluator compares each candidate with this value in the same score (beats_best_known); "
             "the improvement tolerance, where one applies, is in the package notes.",
             "Compare only on this exact instance and evaluator; a record is not a ranking across instances."]
    if maintained == "leaderboard":
        notes.append("Leaderboard entries were measured by their submitters under the benchmark's protocol; "
                     "Arena has not rerun them.")
    else:
        notes.append("Best known is not proven optimal unless the package notes say so.")
    if family == "miplib":
        notes.append("MIPLIB lists the objective in the model's own sense; the value here is its minimisation form.")
    record = {"maintained_as": maintained, "listed_value": problem["parameters"]["best_known"]}
    if family == "miplib":
        record["objective_sense"] = facts["objective_sense"]
    bound = problem["parameters"].get("lower_bound")
    if type(bound) in (int, float) and math.isfinite(bound):
        record["proven_bound"] = bound
    package_notes = problem.get("notes") or []
    if package_notes:
        record["package_note"] = package_notes[0]
    single = maintained != "leaderboard"
    return {
        "id": task_id + RECORD_SUFFIX, "label": RECORD_LABELS[maintained],
        "kind": "published_reference", "value": value,
        "metric": "score", "metric_label": score_definition(problem["contract"]), "score_space": "raw_task_metric",
        "direction": problem["direction"], "status": "source_reference",
        "scope": "The record this package states for its exact instance, as read when the package was built; "
                 "not a claim about today's world best.",
        "comparison": "same_task_protocol_reference", "automatic_comparison": False,
        "reproduction": "not_recorded", "current_sota": "not_assessed", "validity": None,
        "source": source, "primary_sources": problem.get("sources", []),
        "evaluation": {"case_count": 1 if single else None,
                       "case_count_kind": "candidate_construction" if single else "not_recorded"},
        "record": record, "notes": notes,
    }, None
