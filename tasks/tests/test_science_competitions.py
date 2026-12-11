"""Scorers of the competitions collection: worked examples of the organisers, exact references, invalid outputs.

The catalog records, the seeds and the replays of the organisers' published results are tested in
test_science_competitions_records.py.
"""
from __future__ import annotations

import itertools
import math
import random
import sys
import tempfile
import types
import unittest
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite" / "_lib"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from autoresearch_suite import competition_azspcs as azspcs  # noqa: E402
from autoresearch_suite import competition_cgshop as cgshop  # noqa: E402
from autoresearch_suite import competition_data  # noqa: E402
from autoresearch_suite import competition_pace as pace  # noqa: E402
from autoresearch_suite import competition_predict as predict  # noqa: E402
from autoresearch_suite import sandboxed  # noqa: E402
from autoresearch_suite.runtime import CandidateError  # noqa: E402
from suite_test_support import load, registered  # noqa: E402

RECORDS = load("catalog/science/competitions.json")
BY_ID = {r["id"]: r for r in RECORDS}
# The source's tests read seeds and contracts from its generator (scripts/science_competitions.py), which is not
# part of this library; the same values are read from the generated packages, keyed by the family each states.
FAMILIES = registered("competitions")


STATEMENT_GRID = "(9,5,10,11), (-1,4,1), (12,8,3,2,-1,16), (-3,6,1,15), (-2,13,7,14)"  # worked example of the contest page, n = 2


STATEMENT_GR = ("SECTION Graph\nNodes 5\nEdges 6\nE 1 2 1\nE 1 4 3\nE 3 2 3\nE 2 4 4\nE 3 5 10\nE 4 5 1\nEND\n"
                "SECTION Terminals\nTerminals 2\nT 2\nT 4\nEND\nEOF\n")  # example graph of the PACE 2018 statement, Appendix A


# Instance "tiny10" and its example solution from the Instance Format page of CG:SHOP 2022.
TINY10 = {"x": [60941, 66944, 42137, 42146, 63387, 55185], "y": [77185, 32411, 48996, 64522, 19658, 34935],
          "edge_i": [0, 0, 0, 0, 1, 2, 2, 3, 3, 4], "edge_j": [3, 2, 4, 1, 2, 4, 5, 4, 5, 5], "colors": [0, 1, 0, 0, 1, 0, 0, 0, 0, 0]}


# 29 pairwise intersecting edges of rvisp3499 (found by a randomised greedy clique search): at least 29 colours are needed.
RVISP3499_CLIQUE = [28, 82, 172, 261, 451, 829, 886, 1107, 1177, 1189, 1348, 1584, 1653, 1750, 2010, 2160, 2215, 2270, 2555, 2584,
                    2612, 2661, 2676, 2885, 3092, 3159, 3353, 3392, 3427]


def seed(name):
    module = types.ModuleType("seed_" + name)
    exec(compile(FAMILIES[name]["seed"], name, "exec"), module.__dict__)
    return module


def prepared(record):
    name = record["parameters"].get("data")
    return name is None or (competition_data.data_dir() / name).is_file()


def candidate_file(directory, source):
    path = Path(directory) / "candidate.py"
    path.write_text(source)
    return path


class TopswopsTest(unittest.TestCase):
    def test_worked_example_of_the_contest_page(self):
        value, details = azspcs.topswops([3, 6, 5, 1, 4, 2], 6)
        self.assertEqual(value, 10)
        self.assertEqual(details["verification"], "exact_simulation")
        self.assertEqual(azspcs.topswops(np.array([3, 6, 5, 1, 4, 2]), 6)[0], 10)
        self.assertEqual(azspcs.topswops([1, 2, 3], 3)[0], 0)

    def test_exhaustive_maxima_match_oeis_a000375(self):
        # OEIS A000375 begins 0, 1, 2, 4, 7, 10, 16, 22; the contest's best scores for 2, 3, 5 and 7 cards are 1, 2, 7 and 16.
        for n, expected in zip(range(1, 9), (0, 1, 2, 4, 7, 10, 16, 22)):
            best = max(azspcs.topswops(list(deck), n)[0] for deck in itertools.permutations(range(1, n + 1)))
            self.assertEqual(best, expected, n)

    def test_rejects_invalid_decks(self):
        for deck in ([3, 6, 5, 1, 4], [3, 6, 5, 1, 4, 4], [3, 6, 5, 1, 4, 7], [0, 6, 5, 1, 4, 2], [3.0, 6, 5, 1, 4, 2],
                     [True, 6, 5, 3, 4, 2], "365142", None):
            with self.assertRaises(CandidateError):
                azspcs.topswops(deck, 6)

    def test_parse_deck(self):
        self.assertEqual(azspcs.parse_deck(" 3, 6,\n 5, 1, 4, 2 "), [3, 6, 5, 1, 4, 2])


class SteppingStonesTest(unittest.TestCase):
    def test_worked_example_of_the_contest_page(self):
        grid = azspcs.parse_grid(STATEMENT_GRID)
        self.assertEqual(grid[1], [0, 4, 1])
        self.assertEqual(grid[2], [12, 8, 3, 2, 0, 16])
        value, details = azspcs.stepping_stones(grid, 2)
        self.assertEqual(value, 16)
        self.assertEqual(details["filled_cells"], 17)

    def test_only_earlier_numbers_count(self):
        # 2 sits between two ones and its later neighbour 3 does not count for it; 3 touches one 1 and the 2.
        self.assertEqual(azspcs.stepping_stones([[1, 2, 1], [3, 0, 0]], 2)[0], 3)
        with self.assertRaises(CandidateError):
            azspcs.stepping_stones([[1, 2, 1], [0, 3, 0]], 2)  # here 3 would touch 1 + 2 + 1 = 4
        self.assertEqual(azspcs.stepping_stones([[1, 0, 1]], 2)[0], 1)  # nothing placed: m = 1
        self.assertEqual(azspcs.stepping_stones([[1], [2, 0, 0], [1]], 2)[0], 2)  # ragged rows

    def test_rejects_invalid_grids(self):
        cases = {"wrong sum": [[1, 2, 0, 1]], "wrong number of ones": [[1, 2, 1, 1]], "gap": [[1, 2, 1], [0, 4, 0]],
                 "repeat": [[1, 2, 1], [0, 0, 0], [1, 2, 1]], "negative": [[1, -1, 1]], "float": [[1, 2.0, 1]],
                 "not rows": [1, 2, 1], "empty": []}
        for name, grid in cases.items():
            with self.assertRaises(CandidateError, msg=name):
                azspcs.stepping_stones(grid, 4 if name == "repeat" else 2)
        with self.assertRaises(CandidateError):
            azspcs.stepping_stones([[0] * 1000] * 251, 2)  # more than 250000 cells


def exact_conflict(p1, p2, p3, p4):
    """Reference rule with rational parameters: do segments p1p2 and p3p4 share a point that is not an endpoint of both?"""
    r = (p2[0] - p1[0], p2[1] - p1[1])
    s = (p4[0] - p3[0], p4[1] - p3[1])
    w = (p3[0] - p1[0], p3[1] - p1[1])
    cross = r[0] * s[1] - r[1] * s[0]
    if cross != 0:
        t = Fraction(w[0] * s[1] - w[1] * s[0], cross)
        u = Fraction(w[0] * r[1] - w[1] * r[0], cross)
        if not (0 <= t <= 1 and 0 <= u <= 1):
            return False
        return not (t in (0, 1) and u in (0, 1))
    if w[0] * r[1] - w[1] * r[0] != 0:
        return False  # parallel, not collinear
    length = r[0] * r[0] + r[1] * r[1]
    a = Fraction(w[0] * r[0] + w[1] * r[1], length)
    b = Fraction((p4[0] - p1[0]) * r[0] + (p4[1] - p1[1]) * r[1], length)
    low, high = max(Fraction(0), min(a, b)), min(Fraction(1), max(a, b))
    return low < high  # a common piece of positive length; a single common point is an endpoint of both


class PlanePartitionTest(unittest.TestCase):
    def test_intersection_rule_matches_exact_rational_arithmetic(self):
        rng = random.Random(7)
        compared = positive = 0
        for _ in range(60):
            cells = [(x, y) for x in range(5) for y in range(5)]
            points = np.array(rng.sample(cells, 9), dtype=np.int64)
            pairs = [(i, j) for i in range(9) for j in range(i + 1, 9)]
            edges = np.array(rng.sample(pairs, 14), dtype=np.int64)
            for i in range(len(edges)):
                got = cgshop.conflicts_with(points, edges, i, np.arange(len(edges)))
                for j in range(len(edges)):
                    if i == j:
                        self.assertFalse(got[j])
                        continue
                    want = exact_conflict(*(tuple(int(v) for v in points[k]) for k in (*edges[i], *edges[j])))
                    self.assertEqual(bool(got[j]), want, (points.tolist(), edges[i].tolist(), edges[j].tolist()))
                    compared += 1
                    positive += want
        self.assertGreater(positive, 500)  # the small grid makes crossings, T-junctions and overlaps frequent
        self.assertGreater(compared - positive, 500)

    def test_degenerate_pairs(self):
        points = np.array([[0, 0], [4, 0], [2, 0], [2, 3], [6, 0], [2, -3], [0, 3]], dtype=np.int64)
        edges = np.array([[0, 1], [2, 3], [0, 2], [1, 4], [3, 5], [0, 6], [0, 4]], dtype=np.int64)
        hit = lambda i, j: bool(cgshop.conflicts_with(points, edges, i, np.array([j]))[0])  # noqa: E731
        self.assertTrue(hit(0, 1))    # endpoint of one edge inside the other
        self.assertTrue(hit(0, 2))    # collinear overlap from a shared endpoint
        self.assertFalse(hit(0, 3))   # collinear, touching only at the shared endpoint
        self.assertTrue(hit(0, 4))    # proper crossing
        self.assertFalse(hit(0, 5))   # shared endpoint, different directions
        self.assertTrue(hit(0, 6))    # one edge contained in the other
        self.assertFalse(hit(1, 5))   # disjoint

    def test_statement_example_solution_is_valid(self):
        points = np.array(list(zip(TINY10["x"], TINY10["y"])), dtype=np.int64)
        edges = np.array(list(zip(TINY10["edge_i"], TINY10["edge_j"])), dtype=np.int64)
        cgshop.check_plane_instance(points, edges)
        value, details = cgshop.plane_partition(TINY10["colors"], points, edges)
        self.assertEqual(value, 2)
        self.assertEqual(details["pairs_checked"], 28 + 1)
        self.assertEqual(cgshop.plane_partition(list(range(10)), points, edges)[0], 10)
        for colors in ([0] * 10, TINY10["colors"][:9], [-1] + TINY10["colors"][1:], [0.0] + TINY10["colors"][1:], "0100100000"):
            with self.assertRaises(CandidateError):
                cgshop.plane_partition(colors, points, edges)

    def test_instance_checks(self):
        raw = {"points": {"xs": [0.0, 1.0, 2.0], "ys": [0.0, 1.0, 0.0]}, "edges": {"start": [0, 1], "end": [1, 2]}}
        points, edges = cgshop.parse_plane_instance(raw)
        self.assertEqual(points.dtype, np.int64)
        self.assertEqual(edges.tolist(), [[0, 1], [1, 2]])
        for broken in ({"points": {"xs": [0.5, 1.0], "ys": [0.0, 1.0]}, "edges": {"start": [0], "end": [1]}},
                       {"points": {"xs": [0.0, 0.0], "ys": [1.0, 1.0]}, "edges": {"start": [0], "end": [1]}},
                       {"points": {"xs": [0.0, 1.0], "ys": [0.0, 1.0]}, "edges": {"start": [0, 1], "end": [1, 0]}},
                       {"points": {"xs": [0.0, float(2 ** 31)], "ys": [0.0, 1.0]}, "edges": {"start": [0], "end": [1]}}):
            with self.assertRaises(ValueError):
                cgshop.parse_plane_instance(broken)

    @unittest.skipUnless(prepared(BY_ID["competition-cgshop-2022-plane-partition-rvisp3499"]), "instance not prepared")
    def test_pinned_instance_and_clique_lower_bound(self):
        parameters = BY_ID["competition-cgshop-2022-plane-partition-rvisp3499"]["parameters"]
        points, edges = cgshop.plane_instance(parameters["data"], parameters["sha256"])
        self.assertEqual((len(points), len(edges)), (parameters["points"], parameters["edges"]))
        self.assertEqual(len(RVISP3499_CLIQUE), parameters["lower_bound"])
        for position, edge in enumerate(RVISP3499_CLIQUE):
            rest = np.array(RVISP3499_CLIQUE[position + 1:], dtype=np.int64)
            self.assertTrue(cgshop.conflicts_with(points, edges, edge, rest).all())
        with self.assertRaises(ValueError):
            cgshop.plane_instance(parameters["data"], "0" * 64)


class MotionPlanTest(unittest.TestCase):
    def test_hand_made_plans(self):
        makespan, distance, _ = cgshop.motion_plan([{0: "E"}, {0: "E"}, {0: "N"}], [(0, 0)], [(2, 1)], [])
        self.assertEqual((makespan, distance), (3, 3))
        # A robot may follow another one that leaves its cell in the same direction in the same step.
        makespan, distance, _ = cgshop.motion_plan([{0: "E", 1: "E"}], [(0, 0), (1, 0)], [(1, 0), (2, 0)], [])
        self.assertEqual((makespan, distance), (1, 2))
        self.assertEqual(cgshop.motion_plan([[(0, "N")], {"0": "S"}], [(0, 0)], [(0, 0)], [])[:2], (2, 2))  # pairs and string keys
        self.assertEqual(cgshop.motion_plan([], [(0, 0)], [(0, 0)], [])[:2], (0, 0))
        self.assertEqual(cgshop.motion_plan([{}, {0: "W"}], [(1, 0)], [(0, 0)], [])[:2], (2, 1))  # an idle step counts as time

    def test_rejects_rule_violations(self):
        cases = {
            "swap": ([{0: "E", 1: "W"}], [(0, 0), (1, 0)], [(1, 0), (0, 0)], []),
            "perpendicular entry": ([{0: "E", 1: "N"}], [(0, 0), (1, 0)], [(1, 0), (1, 1)], []),
            "occupied cell": ([{0: "E"}], [(0, 0), (1, 0)], [(1, 0), (2, 0)], []),
            "same target cell": ([{0: "E", 1: "W"}], [(0, 0), (2, 0)], [(1, 0), (1, 1)], []),
            "obstacle": ([{0: "E"}], [(0, 0)], [(1, 0)], [(1, 0)]),
            "unfinished": ([{0: "E"}], [(0, 0)], [(2, 0)], []),
            "unknown robot": ([{3: "E"}], [(0, 0)], [(1, 0)], []),
            "bad direction": ([{0: "NE"}], [(0, 0)], [(1, 1)], []),
            "two moves in a step": ([[(0, "E"), (0, "E")]], [(0, 0)], [(2, 0)], []),
            "not steps": ("E", [(0, 0)], [(1, 0)], []),
        }
        for name, (steps, starts, targets, obstacles) in cases.items():
            with self.assertRaises(CandidateError, msg=name):
                cgshop.motion_plan(steps, starts, targets, obstacles)

    def test_instance_checks(self):
        raw = {"start_points": {"xs": [0, 1], "ys": [0, 0]}, "target_points": {"xs": [1, 0], "ys": [1, 1]}, "obstacles": {"xs": [5], "ys": [5]}}
        self.assertEqual(cgshop.parse_motion_instance(raw), ([(0, 0), (1, 0)], [(1, 1), (0, 1)], [(5, 5)]))
        raw["obstacles"] = {"xs": [0], "ys": [0]}
        with self.assertRaises(ValueError):
            cgshop.parse_motion_instance(raw)

    @unittest.skipUnless(prepared(BY_ID["competition-cgshop-2021-motion-planning-small-free-001"]), "instance not prepared")
    def test_pinned_instance_and_distance_lower_bound(self):
        parameters = BY_ID["competition-cgshop-2021-motion-planning-small-free-001"]["parameters"]
        starts, targets, obstacles = cgshop.motion_instance(parameters["data"], parameters["sha256"])
        self.assertEqual((len(starts), len(obstacles)), (parameters["robots"], parameters["obstacles"]))
        self.assertTrue(all(0 <= v <= 9 for cell in starts + targets for v in cell))
        # Without obstacles every robot needs at least its Manhattan distance.
        self.assertEqual(sum(abs(s[0] - t[0]) + abs(s[1] - t[1]) for s, t in zip(starts, targets)), parameters["lower_bound"])
        self.assertLess(parameters["lower_bound"], parameters["best_known"])


def brute_force_steiner(n, edges, terminals):
    """Smallest weight of a tree containing all terminals, by enumerating edge subsets (tiny graphs only)."""
    best = None
    for size in range(len(terminals) - 1, n):
        for subset in itertools.combinations(edges, size):
            vertices = {v for u, w, _ in subset for v in (u, w)}
            if not set(terminals) <= vertices or len(vertices) != size + 1:
                continue
            reached, frontier = set(), [terminals[0]]
            while frontier:
                v = frontier.pop()
                if v in reached:
                    continue
                reached.add(v)
                frontier += [b if a == v else a for a, b, _ in subset if v in (a, b)]
            if reached == vertices:  # size + 1 connected vertices with size edges: a tree
                weight = sum(w for _, _, w in subset)
                best = weight if best is None else min(best, weight)
    return best


class SteinerTreeTest(unittest.TestCase):
    def test_statement_example(self):
        n, edges, terminals = pace.parse_gr(STATEMENT_GR)
        self.assertEqual((n, len(edges), terminals), (5, 6, [2, 4]))
        self.assertEqual(pace.steiner_tree([(2, 4)], n, edges, terminals)[0], 4)
        self.assertEqual(pace.steiner_tree([(1, 2), (4, 1)], n, edges, terminals)[0], 4)   # either orientation
        self.assertEqual(pace.steiner_tree([[2, 3], [3, 5], [5, 4]], n, edges, terminals)[0], 14)
        self.assertEqual(brute_force_steiner(n, edges, terminals), 4)
        self.assertEqual(pace.steiner_tree(seed("competition_pace_steiner_tree").solve(n, list(edges), list(terminals)), n, edges, terminals)[0], 4)

    def test_rejects_invalid_trees(self):
        n, edges, terminals = pace.parse_gr(STATEMENT_GR)
        cases = {"not an edge": [(2, 5)], "repeated edge": [(2, 4), (4, 2)], "cycle": [(1, 2), (2, 4), (4, 1)],
                 "two components": [(1, 2), (4, 5)], "missing terminal": [(1, 2)], "empty": [], "float vertex": [(2.0, 4)],
                 "not a pair": [(2, 4, 4)], "too many edges": [(1, 2), (1, 4), (3, 2), (2, 4), (3, 5)]}
        for name, solution in cases.items():
            with self.assertRaises(CandidateError, msg=name):
                pace.steiner_tree(solution, n, edges, terminals)
        self.assertEqual(pace.steiner_tree([], 3, [(1, 2, 1)], [2])[0], 0)  # one terminal needs no edge

    def test_seed_against_brute_force_on_small_graphs(self):
        rng = random.Random(3)
        solve = seed("competition_pace_steiner_tree").solve
        equal = 0
        for _ in range(25):
            n = 7
            tree = [(i + 1, rng.randrange(1, i + 1), rng.randrange(1, 5)) for i in range(1, n)]  # a random spanning tree
            extra = [(a, b, rng.randrange(1, 5)) for a, b in rng.sample([(a, b) for a in range(1, n + 1) for b in range(a + 1, n + 1)], 6)]
            seen, edges = set(), []
            for u, v, w in tree + extra:
                if (min(u, v), max(u, v)) not in seen:
                    seen.add((min(u, v), max(u, v)))
                    edges.append((u, v, w))
            terminals = rng.sample(range(1, n + 1), 3)
            optimum = brute_force_steiner(n, edges, terminals)
            value, details = pace.steiner_tree(solve(n, list(edges), list(terminals)), n, edges, terminals)
            self.assertGreaterEqual(value, optimum)
            self.assertEqual(details["tree_vertices"], details["tree_edges"] + 1)
            equal += value == optimum
        self.assertGreater(equal, 10)

    def test_parse_errors(self):
        for text in ("SECTION Graph\nNodes 2\nEdges 2\nE 1 2 1\nEND\nSECTION Terminals\nTerminals 1\nT 1\nEND\nEOF\n",
                     STATEMENT_GR.replace("E 1 2 1", "E 1 9 1"), STATEMENT_GR.replace("T 4", "T 2"), "EOF\n"):
            with self.assertRaises(ValueError):
                pace.parse_gr(text)

    @unittest.skipUnless(prepared(BY_ID["competition-pace-2018-steiner-tree-095"]), "instance not prepared")
    def test_pinned_instance(self):
        parameters = BY_ID["competition-pace-2018-steiner-tree-095"]["parameters"]
        n, edges, terminals = pace.instance(parameters["data"], parameters["sha256"])
        self.assertEqual((n, len(edges), len(terminals)), (parameters["vertices"], parameters["edges"], parameters["terminals"]))
        self.assertEqual({w for _, _, w in edges}, {1})
        degree = [0] * (n + 1)
        for u, v, _ in edges:
            degree[u] += 1
            degree[v] += 1
        self.assertEqual(set(degree[1:]), {9})  # 9-regular on 512 vertices, as the hypercube instance hc9u of SteinLib
        # Every tree containing 256 terminals has at least 255 edges of weight 1.
        self.assertLess(len(terminals) - 1, parameters["lower_bound"])
        self.assertLess(parameters["lower_bound"], parameters["best_known"])


class PredictionScoringTest(unittest.TestCase):
    def test_rmse_by_hand(self):
        self.assertAlmostEqual(predict.rmse([1.0, 2.0, 4.0], [1.0, 4.0, 1.0]), math.sqrt(13 / 3), places=15)
        with self.assertRaises(ValueError):
            predict.rmse([1.0], [1.0, 2.0])

    def test_m4_measures_by_hand(self):
        train, test = [[1.0, 2.0, 4.0]], [[5.0, 6.0]]
        smape, mase = predict.m4_errors(train, test, [[4.0, 4.0]], 1)
        self.assertAlmostEqual(smape, (200 * 1 / 9 + 200 * 2 / 10) / 2, places=12)
        self.assertAlmostEqual(mase, ((1 / 1.5) + (2 / 1.5)) / 2, places=12)  # scale: mean of |2-1| and |4-2|
        self.assertEqual(predict.naive_forecasts(train, 2), [[4.0, 4.0]])
        self.assertAlmostEqual(predict.owa(train, test, [[4.0, 4.0]], 1)[0], 1.0, places=15)
        value, details = predict.owa(train, test, [[5.0, 6.0]], 1)
        self.assertEqual((value, details["smape"], details["mase"]), (0.0, 0.0, 0.0))
        # Two series: the measures are means over all forecasts, as mean(Total_smape[i,,]) in the organisers' R code.
        smape2, _ = predict.m4_errors(train + [[2.0, 4.0]], test + [[4.0, 8.0]], [[4.0, 4.0], [4.0, 4.0]], 1)
        self.assertAlmostEqual(smape2, (200 / 9 + 40 + 0 + 200 * 4 / 12) / 4, places=12)
        with self.assertRaises(ValueError):
            predict.m4_errors([[3.0, 3.0]], [[3.0]], [[3.0]], 1)  # constant history: no MASE scale

    def test_real_vector(self):
        self.assertEqual(predict.real_vector([1, 2.5], 2, "x"), [1.0, 2.5])
        for values in ([1.0], [1.0, float("nan")], [1.0, "2"], [1.0, True], (1.0, float("inf")), None):
            with self.assertRaises(CandidateError):
                predict.real_vector(values, 2, "x")

    def test_candidate_runs_isolated_from_the_data(self):
        with tempfile.TemporaryDirectory() as directory:
            target = competition_data.data_dir() / "sampl6_logp.json"
            source = ("def predict(smiles):\n    return [float(len(s)) for s in smiles]\n\n\n"
                      f"def peek(smiles):\n    return open({str(target)!r}).read()\n\n\n"
                      f"def listing(smiles):\n    import os\n    return os.listdir({str(ROOT)!r})\n\n\n"
                      "def spawn(smiles):\n    import subprocess\n    return subprocess.run(['true']).returncode\n")
            module = sandboxed.source_program(candidate_file(directory, source), name="isolation_candidate")  # unexecuted
            self.assertEqual(predict.run_sandboxed(module, "predict", [["CC", "CCO"]], 30), [2.0, 3.0])
            for entry in ("peek", "listing", "spawn"):
                with self.assertRaises(CandidateError, msg=entry):
                    predict.run_sandboxed(module, entry, [["CC"]], 30)

    @unittest.skipUnless(all(prepared(BY_ID[i]) for i in ("competition-sampl6-logp", "competition-sampl7-logp", "competition-m4-weekly")),
                         "data not prepared")
    def test_prepared_data(self):
        for task_id, count in (("competition-sampl6-logp", 11), ("competition-sampl7-logp", 22)):
            parameters = BY_ID[task_id]["parameters"]
            data = competition_data.load_json(parameters["data"], parameters["sha256"])
            self.assertEqual((len(data["ids"]), len(data["smiles"]), len(data["logp"])), (count, count, count))
            self.assertEqual(parameters["molecules"], count)
        parameters = BY_ID["competition-m4-weekly"]["parameters"]
        data = competition_data.load_json(parameters["data"], parameters["sha256"])
        self.assertEqual((len(data["train"]), len(data["test"]), data["horizon"], data["frequency"]), (359, 359, 13, 1))
        self.assertEqual((min(map(len, data["train"])), max(map(len, data["train"]))), (80, 2597))
        self.assertTrue(all(len(row) == 13 for row in data["test"]))
        self.assertGreater(min(min(row) for row in data["train"] + data["test"]), 0)
        # The naive forecast scores the workbook's Naive2 values (9.161, 2.777) and OWA 1.
        smape, mase = predict.m4_errors(data["train"], data["test"], predict.naive_forecasts(data["train"], 13), 1)
        self.assertEqual([round(smape, 3), round(mase, 3)], parameters["naive2_published"])


if __name__ == "__main__":
    unittest.main()
