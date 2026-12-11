"""Best-known records of instance-level packages, read as inert reference anchors.

A package of these families states one record for its exact instance in
``problem.json`` (``parameters.best_known``). Its pinned evaluator compares every
candidate with that value in the task's own score (``beats_best_known``), so the
record is a reference in the raw task metric. A catalog record's reviewed value
(``state_of_the_art``) is read the same way, by its kind; a published value counts
only when the record states that it was obtained under the task's own protocol.
Nothing here executes task code.
"""
from __future__ import annotations

import math
import re

# How the record of a family is maintained. A leaderboard value was measured by its
# submitters under the benchmark's protocol; a table value belongs to one construction;
# a literature value has no maintained table and is the best cut found in the papers read,
# replayed from a published solution (the G-set graphs); a competition value is the best result
# the organisers publish for the task's instance or data set, in their final standings, final
# report or collection of submitted solutions.
COMPETITION_FAMILIES = (
    "competition_azspcs_stepping_stones", "competition_azspcs_topswops", "competition_cgshop_motion_planning",
    "competition_cgshop_plane_partition", "competition_m4_forecast", "competition_pace_steiner_tree",
    "competition_sampl_logp",
)
RECORD_FAMILIES = {
    "admet": "leaderboard", "matbench": "leaderboard",
    "cvrp": "maintained_table", "dnacode": "maintained_table", "epfl": "maintained_table",
    "jssp": "maintained_table", "maxcut": "literature", "miplib": "maintained_table",
    "qap": "maintained_table", "snake": "maintained_table", "sortnet": "maintained_table",
    "sphere": "maintained_table", "thomson": "maintained_table",
    **dict.fromkeys(COMPETITION_FAMILIES, "competition"),
}
RECORD_LABELS = {
    "leaderboard": "Best value on the benchmark's public leaderboard",
    "maintained_table": "Best-known value in the maintained public record",
    "literature": "Best-known value in the literature, replayed from a published solution",
    "competition": "Best result in the competition's published standings or solution collection",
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
    "published_value": ("Published value under this task's protocol",
                        "Published for the same data, split and metric as this task. It is one published result, not a "
                        "best-known value; later work may report better ones."),
}
PUBLISHED_VALUE = "published_value"
OTHER_PROTOCOL_NOTE = ("The catalog record states a published value that was not obtained under this task's protocol (another "
                       "split, budget or test set, or a value no publication states); it is a comparison value in the package "
                       "text, not a reference anchor.")
_SCORE = re.compile(r"Score: (.+?), (?:minimized|maximized)")


def is_record_anchor(anchor: dict) -> bool:
    return str(anchor.get("id", "")).endswith(RECORD_SUFFIX)


def is_state_anchor(anchor: dict) -> bool:
    return str(anchor.get("id", "")).endswith(STATE_SUFFIX)


def same_protocol_published_value(problem: dict) -> bool:
    """Whether the record states that its published value was obtained under this task's own protocol.

    Two statements of the catalog record are required. The value is marked protocol-identical, by the
    record's own flag or, where the record has none, by the entry of its reference list that carries the
    recorded value. And the task's reviewed label calls its reference a published value, which the task
    library reserves for evaluators with a recorded check against that value. A value of another split or
    budget, a value recomputed here that no publication states, and a leaderboard computed on a
    competition's hidden test set meet neither or only the first: they stay in the package text.
    """
    state = problem.get("state_of_the_art") or {}
    if "protocol_identical" in state:
        stated = state["protocol_identical"] is True
    else:
        stated = any(type(entry) is dict and entry.get("protocol_identical") is True and type(entry.get("value")) in (int, float)
                     and entry["value"] == state.get("value") for entry in state.get("references") or [])
    return stated and (problem.get("labels") or {}).get("reference") == PUBLISHED_VALUE


def _stated_value(problem: dict) -> bool:
    state = problem.get("state_of_the_art") or {}
    value = state.get("value")
    return state.get("kind") in STATE_KINDS and type(value) in (int, float) and math.isfinite(value)


def has_state_of_the_art(problem: dict) -> bool:
    """A numeric reviewed value that is a reference in the task's own score."""
    if not _stated_value(problem):
        return False
    return problem["state_of_the_art"]["kind"] != PUBLISHED_VALUE or same_protocol_published_value(problem)


def other_protocol_value(problem: dict) -> bool:
    """A numeric published value of the catalog record that is not a reference of this task's protocol."""
    return _stated_value(problem) and not has_state_of_the_art(problem)


def state_of_the_art_anchor(task_id: str, problem: dict, source: dict) -> dict:
    """A published-reference anchor for the reference value the catalog record states for this task."""
    state = problem["state_of_the_art"]
    label, caveat = STATE_KINDS[state["kind"]]
    record = {"maintained_as": "catalog_record", "listed_value": state["value"], "state_kind": state["kind"],
              "as_of": state.get("as_of")}
    seed_note = ("No recorded seed score is better than this value in the task's direction; the registry tests "
                 "check that, and the prize collections' own tests compare their seeds with it.")
    if state["kind"] == PUBLISHED_VALUE:
        record["protocol_identical"] = True
        seed_note = "No recorded seed score is better than this value in the task's direction; the registry tests check that."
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
        "record": record,
        "notes": [caveat, seed_note, "Compare only on this exact task and evaluator."],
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
    state = problem.get("state_of_the_art") or {}
    if maintained == "competition" and (state.get("kind") != "best_known" or state.get("value") != value):
        raise ValueError(f"Competition record differs from the catalog record's reviewed value: {task_id}")
    notes = ["The pinned evaluator compares each candidate with this value in the same score (beats_best_known); "
             "the improvement tolerance, where one applies, is in the package notes.",
             "Compare only on this exact instance and evaluator; a record is not a ranking across instances."]
    if maintained == "leaderboard":
        notes.append("Leaderboard entries were measured by their submitters under the benchmark's protocol; "
                     "Arena has not rerun them.")
    elif maintained == "competition":
        notes.append("The best result the organisers publish for this exact instance or data set, obtained under the "
                     "competition's own rules and resources. Where they publish the solution, its replay with this "
                     "evaluator is stated in the package note; the value is not proven optimal.")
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
    if maintained == "competition":
        record["as_of"] = state.get("as_of")
    single = maintained in ("maintained_table", "literature")
    return {
        "id": task_id + RECORD_SUFFIX, "label": RECORD_LABELS[maintained],
        "kind": "published_reference", "value": value,
        "metric": "score", "metric_label": score_definition(problem["contract"]), "score_space": "raw_task_metric",
        "direction": problem["direction"], "status": "source_reference",
        "scope": "The record this package states for its exact instance, as read when the package was built; "
                 "not a claim about today's world best.",
        "comparison": "same_task_protocol_reference", "automatic_comparison": False,
        "reproduction": "not_recorded", "current_sota": "not_assessed", "validity": None,
        "source": source,
        "primary_sources": state.get("sources", []) if maintained == "competition" else problem.get("sources", []),
        "evaluation": {"case_count": 1 if single else None,
                       "case_count_kind": "candidate_construction" if single else "not_recorded"},
        "record": record, "notes": notes,
    }, None
