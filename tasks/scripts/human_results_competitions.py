#!/usr/bin/env python3
"""Replay the best results published by the competition organisers with the tasks' own evaluators.

    python3 scripts/human_results_competitions.py --fetch   # network: fill the cache, score, write the receipt
    python3 scripts/human_results_competitions.py --check   # offline: rebuild the candidates from the cache, re-score, compare
    python3 scripts/human_results_competitions.py --fetch --offline   # no network: write the receipt from a filled cache

--fetch downloads the organisers' final reports, result tables and best
solutions into human-results/competitions/ of the task cache (ARENA_TASK_CACHE_DIR,
default ~/.cache/empira/tasks; never into data/, the only directory an evaluator
reads). The cache then holds the best published solutions: fill it on a review
machine, not on one that evaluates candidates, because the construction tasks call
the candidate in the evaluator's process. Nothing is committed except the
receipt validation/human-results/competitions.json: URL, SHA-256, size and
licence identify every file. Pages that the organisers keep editing (the two
final reports of Al Zimmermann's Programming Contests, the solution listings of
the CG:SHOP instance collection, the SteinLib table) are marked "live": their
digest is that of the retrieval, and the check reports a record that has moved.

Each published solution becomes a candidate program in the cache that returns
it in the task's contract and is scored with suite/<id>/evaluator.py. Integer
scores must match the published value exactly; RMSE and OWA within 1e-9 of
the value recomputed by the organisers' own tables (see TOLERANCE). The M4
forecasts are read from a RAR archive with the unrar program, printed to a
pipe and parsed as text; without unrar that record is reported as blocked.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import lzma
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "suite" / "_lib")]

from arena_task_paths import cache_path, data_root  # noqa: E402
from competition_record_sources import azspcs_holders, azspcs_report, plain, rar_rows, xlsx_sheet  # noqa: E402,F401

PACKAGE = "competitions"
CACHE = cache_path("human-results", PACKAGE)
DATA = data_root() / PACKAGE
OFFLINE = False
RECEIPT = ROOT / "validation" / "human-results" / (PACKAGE + ".json")
DEFINITIONS = ROOT / "catalog" / "science" / "competitions.json"
USER_AGENT = "pinned-data-fetch/1"
EXACT = "exact integer equality with the published value, and valid=True from the evaluator"
TOLERANCE = 1e-9
CLOSE = f"absolute difference at most {TOLERANCE:g} from the value in the organisers' table, and valid=True from the evaluator"

AZSPCS = "https://azspcs.com/Contest/{}/FinalReport"
AZSPCS_LICENCE = "not stated (public final report of Al Zimmermann's Programming Contests); kept in the task cache only, not redistributed"
CGSHOP = "https://cgshop.ibr.cs.tu-bs.de/bip-api"
CGSHOP_LICENCE = "not stated (CG:SHOP Instances Collection, TU Braunschweig); kept in the task cache only, not redistributed"
PACE_COMMIT = "4df73cea9c311faea7d03e6d6bffa8733c34a1aa"
PACE = f"https://raw.githubusercontent.com/PACE-challenge/SteinerTree-PACE-2018-instances/{PACE_COMMIT}/"
SAMPL6_COMMIT = "c661d3985af7fa0ba8c64a1774cfb2363cd31bda"
SAMPL6 = f"https://raw.githubusercontent.com/samplchallenges/SAMPL6/{SAMPL6_COMMIT}/physical_properties/logP/analysis_with_reassigned_categories/"
SAMPL7_COMMIT = "56c855eb7b95c1aef968285c4f2e9fdc54352182"
SAMPL7 = f"https://raw.githubusercontent.com/samplchallenges/SAMPL7/{SAMPL7_COMMIT}/physical_property/logP/analysis/"
SAMPL_LICENCE = "MIT (LICENSE of the challenge repository, Mobley Lab at UC Irvine); kept in the task cache only"
M4_COMMIT = "6c1067e5a57161249b17289a565178dc7a3fb3ca"
M4 = f"https://raw.githubusercontent.com/Mcompetitions/M4-methods/{M4_COMMIT}/"
M4_LICENCE = "not stated (the M4-methods repository has no licence file); kept in the task cache only, not redistributed"


# ---------------------------------------------------------------- files

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def get(url):
    if OFFLINE:
        raise SystemExit(f"{url} is not in the cache and --offline forbids downloading it")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def cached(name, url, licence, *, live=False, refresh=False):
    """Bytes and receipt record of one source file; downloaded when absent (or refreshed)."""
    path = CACHE / name
    if refresh or not path.is_file():
        data = get(url)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        stamp = CACHE / (name + ".retrieved")
        stamp.write_text(dt.date.today().isoformat())
    data = path.read_bytes()
    stamp = CACHE / (name + ".retrieved")
    record = {"url": url, "sha256": sha256(data), "bytes": len(data), "retrieved": stamp.read_text().strip() if stamp.is_file() else None,
              "licence": licence, "cache_path": f"human-results/{PACKAGE}/{name} of the task cache", "committed_path": None}
    if live:
        record["live_page"] = True
    return data, record


# ---------------------------------------------------------------- candidates and scoring

def write_candidate(task_id, signature, value, origin):
    directory = CACHE / "candidates"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (task_id + ".py")
    path.write_text(f'"""Published result for {task_id}, from {origin}."""\n\n\ndef {signature}:\n    return {value!r}\n')
    return path


def score(task_id, candidate):
    """(score, valid, seconds, error) from the task's generated evaluator, run as a separate process."""
    evaluator = ROOT / "suite" / task_id / "evaluator.py"
    if not evaluator.is_file():
        return None, None, None, f"{evaluator.relative_to(ROOT)} is missing"
    result = subprocess.run([sys.executable, str(evaluator), str(candidate)], capture_output=True, text=True, timeout=110, cwd=ROOT)
    try:
        payload = json.loads(result.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return None, None, None, (result.stderr or "no JSON output")[-300:]
    value = payload.get("score")
    if isinstance(value, float) and value.is_integer() and payload.get("verification", "").startswith("exact"):
        value = int(value)
    return value, payload.get("valid"), payload.get("elapsed_seconds"), payload.get("error")


def reproduce(task_id, signature, value, origin, published, tolerance=None):
    candidate = write_candidate(task_id, signature, value, origin)
    got, valid, seconds, error = score(task_id, candidate)
    if got is None:
        status = "blocked"
    elif tolerance is None:
        status = "reproduced" if valid and got == published else "mismatch"
    else:
        status = "reproduced" if valid and abs(got - published) <= tolerance else "mismatch"
    return {"status": status, "evaluator_score": got, "published_value": published, "tolerance": EXACT if tolerance is None else CLOSE,
            "seconds": seconds,
            "details": f"Candidate human-results/{PACKAGE}/candidates/{candidate.name} of the task cache returns the published result from {origin}; scored by suite/{task_id}/evaluator.py, "
                       f"valid={valid}" + (f", error: {error}" if error else "") + "."}


def entry(record, evidence, human_best, construction, reproduction, notes):
    state = record["state_of_the_art"]
    return {"recorded": {"kind": state["kind"], "value": state["value"], "source": "catalog/science/competitions.json state_of_the_art"},
            "attribution": state["attribution"], "attribution_evidence": evidence, "human_best": human_best,
            "construction": construction, "reproduction": reproduction, "notes": notes}


# ---------------------------------------------------------------- tasks

def azspcs(recs, tasks, tables, refresh, task_id, contest_name, label, signature, parse, table_key):
    record = recs[task_id]
    n = record["parameters"]["n"]
    url = AZSPCS.format(contest_name)
    page, tables[table_key] = cached(f"azspcs-{contest_name.lower()}-final-report.html", url, AZSPCS_LICENCE, live=True, refresh=refresh)
    contest, later = azspcs_report(page, label)
    best, holder, when, solution, where = contest[n]["score"], None, None, contest[n]["solutions"][0], "best solutions received for each problem"
    if n in later and later[n]["scores"] and max(later[n]["scores"]) > best:
        best, holder, when = later[n]["scores"][-1], later[n]["holders"][-1], later[n]["dates"][-1]
        solution, where = later[n]["solution"], "best improvements received after the contest ended"
    if holder is None:  # the record is the contest's best: its holders are in the report's table of solvers
        named = azspcs_holders(page, label).get(n, [])
        if named:
            holder, when = " and ".join(dict.fromkeys(name for name, _ in named)), named[0][1]
    replayed = sum(len(c["solutions"]) for c in contest.values()) + sum(1 for x in later.values() if x["solution"])
    reproduction = reproduce(task_id, signature, parse(solution), f"{url} (table '{where}')", best)
    year = int(when.split()[2]) if when else record["state_of_the_art"]["sources"][0]["year"]
    by = holder or record["state_of_the_art"]["statement"]
    stale = "" if best == record["state_of_the_art"]["value"] else f" THE REPORT NOW LISTS {best}, NOT THE RECORDED {record['state_of_the_art']['value']}: update the definition."
    tasks[task_id] = entry(
        record, [{"url": url, "locator": f"problem {n}: contest best {contest[n]['score']}; later improvements {later.get(n, {}).get('scores', [])}"}],
        {"value": best, "year": year, "by": by if holder else None, "sources": [{"url": url, "locator": f"table '{where}', problem {n}"}]},
        {**tables[table_key], "note": f"solution of problem {n} parsed from the report (the report prints {replayed} solutions in all)"},
        reproduction,
        "The record holder is a contest entrant (a person running his own program); the report names holders in the table of holders "
        "for contest results and next to each improvement received after the contest." + stale)


def cgshop_plane(recs, tasks, tables, refresh):
    task_id = "competition-cgshop-2022-plane-partition-rvisp3499"
    record = recs[task_id]
    uid = record["parameters"]["instance"]
    listing_url = f"{CGSHOP}/min_plane_subgraph_partition/instances/{uid}/solutions?limit=100&sort=value"
    listing, tables["cgshop2022_solutions"] = cached(f"cgshop2022-{uid}-solutions.json", listing_url, CGSHOP_LICENCE, live=True, refresh=refresh)
    solutions = json.loads(listing)
    best = min(solutions, key=lambda s: s["objective"])
    blob, construction = cached(f"cgshop2022-{uid}-{best['uid']}.json.xz", CGSHOP + best["path"], CGSHOP_LICENCE, refresh=refresh)
    solution = json.loads(lzma.decompress(blob))
    reproduction = reproduce(task_id, "solve(points, edges)", solution["colors"], CGSHOP + best["path"], best["objective"])
    tasks[task_id] = entry(
        record, [{"url": listing_url, "locator": f"{len(solutions)} solutions, objectives {sorted(s['objective'] for s in solutions)}; origin of the best: {solution['meta'].get('origin')}"}],
        {"value": best["objective"], "year": 2022, "by": "team Shadoks (reached the best value on all 225 instances, by the ranking and the scoring rule); submitter of the stored solution not named",
         "sources": [{"url": "https://cgshop.ibr.cs.tu-bs.de/competition/cg-shop-2022/#ranking", "locator": "Ranking: Shadoks 225.0; Rules: one point per instance for the best submitted value"}]},
        construction, reproduction,
        "The solution's stated objective and the evaluator's count of colours agree. Optimality of the value was not examined.")


def cgshop_motion(recs, tasks, tables, refresh):
    task_id = "competition-cgshop-2021-motion-planning-small-free-001"
    record = recs[task_id]
    uid = record["parameters"]["instance"]
    listing_url = f"{CGSHOP}/min_makespan_mapf/instances/{uid}/solutions?limit=100&sort=makespan"
    listing, tables["cgshop2021_solutions"] = cached(f"cgshop2021-{uid}-solutions.json", listing_url, CGSHOP_LICENCE, live=True, refresh=refresh)
    solutions = json.loads(listing)
    best = min(solutions, key=lambda s: (s["energy"], s["makespan"]))
    blob, construction = cached(f"cgshop2021-{uid}-{best['uid']}.json.xz", CGSHOP + best["path"], CGSHOP_LICENCE, refresh=refresh)
    solution = json.loads(lzma.decompress(blob))
    steps = [dict(zip(step["agent_ids"], step["agent_moves"])) for step in solution["time_steps"]]
    reproduction = reproduce(task_id, "plan(starts, targets, obstacles)", steps, CGSHOP + best["path"], best["energy"])
    tasks[task_id] = entry(
        record, [{"url": listing_url, "locator": f"{len(solutions)} solutions, (makespan, energy) pairs {sorted((s['makespan'], s['energy']) for s in solutions)}"}],
        {"value": best["energy"], "year": 2021, "by": None,
         "sources": [{"url": listing_url, "locator": f"solution {best['uid']}: makespan {best['makespan']}, energy {best['energy']}; origin {solution['meta'].get('origin')}"}]},
        construction, reproduction,
        "The collection stores the solutions of the 2021 challenge without naming the teams. The stored energy and the evaluator's "
        "total distance agree, and the plan's makespan is the stored one.")


def pace_steiner(recs, tasks, tables, refresh):
    task_id = "competition-pace-2018-steiner-tree-095"
    record = recs[task_id]
    table, tables["pace2018_track3_bounds"] = cached("pace2018-track3.csv", PACE + "track3.csv", "CC0 1.0 (README and LICENSE of the instance repository); kept in the task cache only", refresh=refresh)
    bounds = {row[0].strip(): (int(row[1]), int(row[2])) for row in csv.reader(io.StringIO(table.decode("utf-8"))) if row and row[0].strip().startswith("instance")}
    lower, upper = bounds["instance095.gr"]
    page, tables["steinlib_puc"] = cached("steinlib-puc.html", "https://steinlib.zib.de/showset.php?PUC",
                                          "not stated (SteinLib, Zuse Institute Berlin); kept in the task cache only, not redistributed", live=True, refresh=refresh)
    row = re.search(r"hc9u</td>(.*?)</tr>", page.decode("latin-1"), re.S)
    cells = [plain(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row.group(1), re.S)] if row else []
    open_in_steinlib = bool(row and "<i>" in row.group(1))
    parameters = record["parameters"]
    same_sizes = cells[:3] == [str(parameters["vertices"]), str(parameters["edges"]), str(parameters["terminals"])]
    agrees = upper == record["state_of_the_art"]["value"] and same_sizes and cells[-1] == str(upper)
    tasks[task_id] = entry(
        record, [{"url": PACE + "track3.csv", "locator": f"row instance095.gr: lower {lower}, upper {upper}"},
                 {"url": "https://steinlib.zib.de/showset.php?PUC", "locator": f"row hc9u: {cells}; italics (optimum unknown): {open_in_steinlib}"}],
        {"value": upper, "year": 2018, "by": None, "sources": [{"url": PACE + "track3.csv", "locator": "row instance095.gr, column upper"}]},
        None,
        {"status": "construction_unavailable", "evaluator_score": None, "published_value": upper,
         "tolerance": EXACT, "seconds": None,
         "details": "The organisers publish bounds but no tree for the heuristic-track instances, and SteinLib publishes no solution files; nothing can be replayed. "
                    f"The recorded value equals the table's upper bound and SteinLib's value for hc9u: {agrees}."},
        "Neither source names the finder of the weight-292 tree. The evaluator is verified on the statement's example and on brute-force optima instead (tests/test_science_competitions.py).")


def sampl(recs, tasks, tables, refresh, tag, base, table_dir, id_column, name_column, key_column):
    task_id = f"competition-sampl{tag}-logp"
    record = recs[task_id]
    data = json.loads((DATA / record["parameters"]["data"]).read_text())
    stats_url = base + table_dir + "/StatisticsTables/statistics.csv"
    collection_url = base + table_dir + "/logP_submission_collection.csv"
    stats_blob, tables[f"sampl{tag}_statistics"] = cached(f"sampl{tag}-statistics.csv", stats_url, SAMPL_LICENCE, refresh=refresh)
    collection_blob, construction = cached(f"sampl{tag}-submission-collection.csv", collection_url, SAMPL_LICENCE, refresh=refresh)
    stats = list(csv.DictReader(io.StringIO(stats_blob.decode("utf-8"))))
    best = min(stats, key=lambda row: float(row["RMSE"]))
    predictions = {}
    for row in csv.DictReader(io.StringIO(collection_blob.decode("utf-8"))):
        predictions.setdefault(row[key_column].strip(), {})[row["Molecule ID"].strip()] = float(row["logP (calc)"])
    chosen = predictions[best[id_column].strip()]
    values = [chosen[i] for i in data["ids"]]
    published = float(best["RMSE"])
    reproduction = reproduce(task_id, "predict(smiles)", values, collection_url, published, tolerance=TOLERANCE)
    # Every submission of the table, recomputed in-process with the scoring function of the evaluator.
    from autoresearch_suite import competition_predict
    worst, compared = 0.0, 0
    for row in stats:
        rows = predictions.get(row[id_column].strip())
        if rows and set(rows) == set(data["ids"]):
            worst = max(worst, abs(competition_predict.rmse([rows[i] for i in data["ids"]], data["logp"]) - float(row["RMSE"])))
            compared += 1
    tasks[task_id] = entry(
        record, [{"url": stats_url, "locator": f"{len(stats)} submissions; lowest RMSE {published} ({best[name_column]}, {best[id_column]})"}],
        # SAMPL7: the organisers' analysis as updated on 9 April 2021
        {"value": published, "year": 2019 if tag == "6" else 2021,
         "by": f"submission '{best[name_column]}' ({best[id_column]}; category {best.get('reassigned_category') or best.get('category')})",
         "sources": [{"url": stats_url, "locator": "row with the lowest RMSE"}]},
        {**construction, "note": f"predictions of the best submission for the {len(values)} molecules, taken from the organisers' collection of submitted predictions"},
        reproduction,
        f"Blind predictions submitted before the measurements were released. In-process recomputation of the RMSE of {compared} of the {len(stats)} "
        f"submissions in the table from the collection: largest absolute difference {worst:.3g}.")


def m4_weekly(recs, tasks, tables, refresh):
    task_id = "competition-m4-weekly"
    record = recs[task_id]
    data = json.loads((DATA / record["parameters"]["data"]).read_text())
    workbook_url = M4 + "Evaluation%20and%20Ranks.xlsx"
    workbook, tables["m4_evaluation_workbook"] = cached("m4-evaluation-and-ranks.xlsx", workbook_url, M4_LICENCE, refresh=refresh)
    rows = xlsx_sheet(workbook, "Point Forecasts-Frequency")
    weekly = {}
    for cells in rows[2:]:
        try:
            weekly[str(cells[1])] = (float(cells[5]), float(cells[12]), float(cells[19]))  # sMAPE, MASE, OWA of the Weekly columns
        except (KeyError, ValueError):
            continue
    best_id = min(weekly, key=lambda name: weekly[name][2])
    smape, mase, owa = weekly[best_id]
    archive_url = M4 + f"Point%20Forecasts/submission-{best_id}.rar"
    archive, construction = cached(f"m4-submission-{best_id}.rar", archive_url, M4_LICENCE, refresh=refresh)
    naive_archive, tables["m4_naive2_forecasts"] = cached("m4-submission-Naive2.rar", M4 + "Point%20Forecasts/submission-Naive2.rar", M4_LICENCE, refresh=refresh)

    def forecasts(blob_name):
        lines = rar_rows(CACHE / blob_name, "W")
        if lines is None:
            return None
        table = {row[0].strip('"'): [float(x) for x in row[1:1 + data["horizon"]]] for row in csv.reader(lines)}
        return [table[i] for i in data["ids"]]

    best_forecasts, naive = forecasts(f"m4-submission-{best_id}.rar"), forecasts("m4-submission-Naive2.rar")
    evidence = [{"url": workbook_url, "locator": f"sheet 'Point Forecasts-Frequency', Weekly columns: {len(weekly)} methods; best OWA {owa:.6f} by {best_id} (sMAPE {smape}, MASE {mase}); Naive2 {weekly['Naive2'][:2]}"}]
    human_best = {"value": record["state_of_the_art"]["value"], "year": 2018, "by": f"M4 submission {best_id} (S. Darin and E. Stellwagen, Business Forecast Systems)",
                  "sources": [{"url": workbook_url, "locator": f"row {best_id}, Weekly: sMAPE {smape}, MASE {mase}, OWA {owa:.6f} (computed in the workbook from the rounded values)"}]}
    if best_forecasts is None:
        reproduction = {"status": "blocked", "evaluator_score": None, "published_value": owa, "tolerance": CLOSE, "seconds": None,
                        "details": "The unrar program is not installed, so the published forecasts could not be read from the RAR archive."}
        notes = "Blocked by a missing tool, not by the source."
    else:
        from autoresearch_suite import competition_predict
        own_smape, own_mase = competition_predict.m4_errors(data["train"], data["test"], best_forecasts, 1)
        naive_smape, naive_mase = competition_predict.m4_errors(data["train"], data["test"], naive, 1)
        own_naive = competition_predict.naive_forecasts(data["train"], data["horizon"])
        same_naive = max(abs(a - b) for x, y in zip(own_naive, naive) for a, b in zip(x, y))
        reference = record["state_of_the_art"]["value"]
        reproduction = reproduce(task_id, "forecast(series, horizon)", best_forecasts, archive_url, reference, tolerance=TOLERANCE)
        rounded = (round(own_smape, 3) == smape and round(own_mase, 3) == mase and round(naive_smape, 3) == weekly["Naive2"][0]
                   and round(naive_mase, 3) == weekly["Naive2"][1])
        if not rounded and reproduction["status"] == "reproduced":
            reproduction["status"] = "mismatch"
        reproduction["details"] += (f" In-process: sMAPE {own_smape:.6f} and MASE {own_mase:.6f} for submission {best_id} (workbook {smape}, {mase}); "
                                    f"{naive_smape:.6f} and {naive_mase:.6f} for the organisers' Naive2 forecasts (workbook {weekly['Naive2'][0]}, {weekly['Naive2'][1]}); "
                                    f"all four agree to the workbook's three decimals: {rounded}. Largest difference between the evaluator's naive forecast and the "
                                    f"organisers' Naive2 forecasts: {same_naive:g}.")
        notes = ("The workbook prints three decimals, so the recorded value is the evaluator's OWA of the published forecasts; it is reproduced when the "
                 "evaluator returns it again and the four error measures round to the workbook's values.")
    tasks[task_id] = entry(record, evidence, human_best,
                           {**construction, "note": "rows W1..W359, columns F1..F13 of the CSV inside the archive, printed by unrar and parsed as text"},
                           reproduction, notes)


# ---------------------------------------------------------------- driver

def environment():
    packages = {}
    for name in ("numpy", "rdkit"):
        try:
            packages[name] = __import__(name).__version__
        except Exception:  # noqa: BLE001 - an absent package is recorded as such
            packages[name] = None
    return {"python": platform.python_version(), "packages": packages, "platform": platform.platform(),
            "unrar": bool(shutil.which("unrar"))}


def run(refresh=False):
    recs = {r["id"]: r for r in json.loads(DEFINITIONS.read_text())}
    tasks, tables = {}, {}
    from importlib import import_module
    az = import_module("autoresearch_suite.competition_azspcs")
    azspcs(recs, tasks, tables, refresh, "competition-azspcs-topswops-97", "Cards", r"(\d+) cards", "construct(n)", az.parse_deck, "azspcs_topswops_report")
    azspcs(recs, tasks, tables, refresh, "competition-azspcs-stepping-stones-31", "SteppingStones", r"n = (\d+)", "construct(n)", az.parse_grid,
           "azspcs_stepping_stones_report")
    cgshop_plane(recs, tasks, tables, refresh)
    cgshop_motion(recs, tasks, tables, refresh)
    pace_steiner(recs, tasks, tables, refresh)
    sampl(recs, tasks, tables, refresh, "6", SAMPL6, "analysis_outputs", "ID", "name", "receipt_id")
    sampl(recs, tasks, tables, refresh, "7", SAMPL7, "analysis_outputs_ranked_submissions", "file name", "method name", "file name")
    m4_weekly(recs, tasks, tables, refresh)
    return {"schema": "artask.human-results/1", "package": PACKAGE, "date": dt.date.today().isoformat(), "environment": environment(),
            "record_tables": tables, "tasks": tasks}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--fetch", action="store_true", help="download what is missing, score and write the receipt")
    group.add_argument("--check", action="store_true", help="re-score from the cache and compare with the receipt (no network)")
    parser.add_argument("--refresh", action="store_true", help="with --fetch: download every file again")
    parser.add_argument("--offline", action="store_true", help="never download: a file missing from the cache is an error")
    args = parser.parse_args()
    global OFFLINE
    OFFLINE = args.offline or args.check
    if args.check:
        missing = [name for name in ("azspcs-cards-final-report.html", "m4-evaluation-and-ranks.xlsx") if not (CACHE / name).is_file()]
        if missing:
            raise SystemExit("the cache is empty; run with --fetch first")
    receipt = run(refresh=args.refresh)
    summary = {tid: (e["reproduction"]["status"], e["reproduction"]["evaluator_score"], e["reproduction"]["published_value"]) for tid, e in receipt["tasks"].items()}
    if args.fetch:
        RECEIPT.parent.mkdir(parents=True, exist_ok=True)
        RECEIPT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n")
    else:
        stored = json.loads(RECEIPT.read_text())
        changed = [tid for tid, e in receipt["tasks"].items()
                   if (e["reproduction"]["status"], e["reproduction"]["evaluator_score"]) !=
                   (stored["tasks"][tid]["reproduction"]["status"], stored["tasks"][tid]["reproduction"]["evaluator_score"])]
        if changed:
            print(json.dumps(summary, indent=2))
            raise SystemExit("re-scored results differ from the receipt: " + ", ".join(changed))
    print(json.dumps(summary, indent=2))
    bad = [tid for tid, (status, _, _) in summary.items() if status in ("mismatch", "blocked")]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
