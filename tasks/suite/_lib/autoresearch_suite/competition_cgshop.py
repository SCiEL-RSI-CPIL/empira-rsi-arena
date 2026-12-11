"""Exact checkers for two CG:SHOP challenges (cgshop.ibr.cs.tu-bs.de).

CG:SHOP 2022, Minimum Partition into Plane Subgraphs: the edges of a
straight-line graph with integer vertex coordinates are coloured so that no
two edges of one colour intersect; the objective is the number of colours.
CG:SHOP 2021, Coordinated Motion Planning: unit-square robots on the integer
grid move in parallel steps from start to target cells; the objectives are the
makespan and the total distance travelled.

Both checkers work on the instances of the organisers' instance collection
(read through competition_data with a pinned SHA-256) and use integer
arithmetic only.
"""
from __future__ import annotations

import numpy as np

from .competition_azspcs import integer, sequence
from .competition_data import load_json
from .runtime import require

COORDINATE_LIMIT = 2 ** 30  # products of two coordinate differences then stay below 2**62


# --- CG:SHOP 2022: minimum partition into plane subgraphs -----------------------

def plane_instance(name, sha256):
    """Return (points, edges) as int64 arrays of shape (n, 2) and (m, 2)."""
    raw = load_json(name, sha256)
    return parse_plane_instance(raw)


def parse_plane_instance(raw):
    xs, ys = raw["points"]["xs"], raw["points"]["ys"]
    if len(xs) != len(ys) or any(float(v) != int(v) for v in xs + ys):
        raise ValueError("vertex coordinates must be integers")
    points = np.array([[int(x), int(y)] for x, y in zip(xs, ys)], dtype=np.int64)
    edges = np.array(list(zip(raw["edges"]["start"], raw["edges"]["end"])), dtype=np.int64).reshape(-1, 2)
    check_plane_instance(points, edges)
    return points, edges


def check_plane_instance(points, edges):
    if np.abs(points).max(initial=0) >= COORDINATE_LIMIT:
        raise ValueError("coordinates exceed the exact int64 range of the checker")
    if len(np.unique(points, axis=0)) != len(points):
        raise ValueError("two vertices share a position")
    if len(edges) and (edges.min() < 0 or edges.max() >= len(points) or (edges[:, 0] == edges[:, 1]).any()):
        raise ValueError("an edge has an endpoint outside the vertex set or is a loop")
    if len(np.unique(np.sort(edges, axis=1), axis=0)) != len(edges):
        raise ValueError("an edge is listed twice")


def _orientation(ax, ay, bx, by, cx, cy):
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def conflicts_with(points, edges, index, others):
    """Boolean array: which of the edges ``others`` intersect edge ``index``.

    Two edges intersect when they have a common point that is not a common
    endpoint (the challenge's rule): a proper crossing, an endpoint of one in
    the interior of the other, or a collinear overlap. Exact for integer
    coordinates below COORDINATE_LIMIT in absolute value.
    """
    others = np.asarray(others, dtype=np.int64)
    a, b = edges[index]
    c, d = edges[others, 0], edges[others, 1]
    ax, ay = points[a]
    bx, by = points[b]
    cx, cy = points[c, 0], points[c, 1]
    dx, dy = points[d, 0], points[d, 1]
    o1 = np.sign(_orientation(ax, ay, bx, by, cx, cy))
    o2 = np.sign(_orientation(ax, ay, bx, by, dx, dy))
    o3 = np.sign(_orientation(cx, cy, dx, dy, ax, ay))
    o4 = np.sign(_orientation(cx, cy, dx, dy, bx, by))
    # Closed segments meet: proper crossing, or a zero orientation whose point lies in the other's bounding box.
    proper = (o1 * o2 < 0) & (o3 * o4 < 0)
    lo_x, hi_x, lo_y, hi_y = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
    c_on_ab = (o1 == 0) & (cx >= lo_x) & (cx <= hi_x) & (cy >= lo_y) & (cy <= hi_y)
    d_on_ab = (o2 == 0) & (dx >= lo_x) & (dx <= hi_x) & (dy >= lo_y) & (dy <= hi_y)
    mn_x, mx_x, mn_y, mx_y = np.minimum(cx, dx), np.maximum(cx, dx), np.minimum(cy, dy), np.maximum(cy, dy)
    a_on_cd = (o3 == 0) & (ax >= mn_x) & (ax <= mx_x) & (ay >= mn_y) & (ay <= mx_y)
    b_on_cd = (o4 == 0) & (bx >= mn_x) & (bx <= mx_x) & (by >= mn_y) & (by <= mx_y)
    meet = proper | c_on_ab | d_on_ab | a_on_cd | b_on_cd
    # Edges with a common endpoint meet there; they intersect elsewhere only when they are
    # collinear and leave the shared vertex in the same direction (then they overlap).
    shared_a = (c == a) | (d == a)
    shared_b = (c == b) | (d == b)
    shared = shared_a | shared_b
    px = np.where(shared_a, ax, bx)  # the shared vertex
    py = np.where(shared_a, ay, by)
    qx = np.where(shared_a, bx, ax)  # the other end of this edge
    qy = np.where(shared_a, by, ay)
    far_is_d = np.where(shared_a, c == a, c == b)
    rx = np.where(far_is_d, dx, cx)  # the other end of the other edge
    ry = np.where(far_is_d, dy, cy)
    collinear = _orientation(px, py, qx, qy, rx, ry) == 0
    same_side = (qx - px) * (rx - px) + (qy - py) * (ry - py) > 0
    result = np.where(shared, collinear & same_side, meet)
    result[others == index] = False
    return result


def plane_partition(colors, points, edges):
    """Validate an edge colouring and return the number of colours used.

    ``colors`` assigns one nonnegative integer to every edge, in the order of
    the instance. The colouring is valid when no two edges of the same colour
    intersect; every pair of edges inside every colour class is tested.
    """
    m = len(edges)
    colors = sequence(colors, "colors")
    require(len(colors) == m, f"return one colour for each of the {m} edges")
    values = np.array([integer(c, "colour") for c in colors], dtype=np.int64)
    require(m == 0 or values.min() >= 0, "colours must be nonnegative integers")
    used = np.unique(values)
    order = np.argsort(values, kind="stable")
    bounds = np.searchsorted(values[order], used, side="left").tolist() + [m]
    pairs = 0
    for k in range(len(used)):
        members = order[bounds[k]:bounds[k + 1]]
        for position in range(len(members) - 1):
            rest = members[position + 1:]
            hit = conflicts_with(points, edges, int(members[position]), rest)
            pairs += len(rest)
            if hit.any():
                other = int(rest[int(np.flatnonzero(hit)[0])])
                require(False, f"edges {int(members[position])} and {other} have colour {int(used[k])} and intersect")
    return len(used), {"colors": int(len(used)), "edges": m, "pairs_checked": pairs,
                       "largest_class": int(np.bincount(np.searchsorted(used, values)).max()) if m else 0,
                       "verification": "exact_pairwise_intersection"}


# --- CG:SHOP 2021: coordinated motion planning ------------------------------------

MOVES = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
MAX_STEPS = 100_000


def motion_instance(name, sha256):
    """Return (starts, targets, obstacles) as lists of (x, y) integer pairs."""
    return parse_motion_instance(load_json(name, sha256))


def parse_motion_instance(raw):
    def pairs(block):
        if len(block["xs"]) != len(block["ys"]):
            raise ValueError("coordinate lists differ in length")
        return [(int(x), int(y)) for x, y in zip(block["xs"], block["ys"])]
    starts, targets, obstacles = pairs(raw["start_points"]), pairs(raw["target_points"]), pairs(raw["obstacles"])
    if len(starts) != len(targets) or len(set(starts)) != len(starts) or len(set(targets)) != len(targets):
        raise ValueError("starts and targets must be equally many distinct cells")
    if set(obstacles) & (set(starts) | set(targets)):
        raise ValueError("an obstacle coincides with a start or target cell")
    return starts, targets, obstacles


def motion_plan(steps, starts, targets, obstacles):
    """Simulate a plan and return (makespan, total distance).

    ``steps`` is a sequence of parallel motion steps; each step maps robot
    indices to one of "N", "S", "E", "W" (a dict, or a sequence of
    (robot, direction) pairs). The rules are the challenge's: a robot moves at
    most once per step; no robot enters an obstacle; no two robots enter the
    same cell; a robot may enter a cell occupied at the start of the step only
    when the robot there moves in the same direction in the same step. After
    the last step every robot must be on its target. The makespan is the number
    of steps and the distance is the number of single-robot moves.
    """
    steps = sequence(steps, "steps")
    require(len(steps) <= MAX_STEPS, f"at most {MAX_STEPS} steps are accepted")
    count = len(starts)
    position = list(starts)
    occupied = {cell: robot for robot, cell in enumerate(position)}
    blocked = set(obstacles)
    distance = 0
    for number, step in enumerate(steps):
        items = step.items() if isinstance(step, dict) else sequence(step, f"step {number}")
        moves = {}
        for item in items:
            require(isinstance(item, (tuple, list)) and len(item) == 2, f"step {number}: give (robot, direction) pairs")
            robot, direction = item
            if isinstance(robot, str):
                require(robot.isdigit(), f"step {number}: robot index {robot!r} is not an integer")
                robot = int(robot)
            robot = integer(robot, "robot index")
            require(0 <= robot < count, f"step {number}: robot {robot} does not exist")
            require(direction in MOVES, f"step {number}: direction must be one of N, S, E, W")
            require(robot not in moves, f"step {number}: robot {robot} moves twice")
            moves[robot] = direction
        entering = {}
        for robot, direction in moves.items():
            dx, dy = MOVES[direction]
            cell = (position[robot][0] + dx, position[robot][1] + dy)
            require(cell not in blocked, f"step {number}: robot {robot} enters the obstacle at {cell}")
            require(cell not in entering, f"step {number}: robots {entering.get(cell)} and {robot} enter the same cell {cell}")
            entering[cell] = robot
            other = occupied.get(cell)
            if other is not None:
                require(moves.get(other) == direction,
                        f"step {number}: robot {robot} enters {cell}, which robot {other} does not leave in the same direction")
        for robot in moves:
            del occupied[position[robot]]
        for cell, robot in entering.items():
            position[robot] = cell
            occupied[cell] = robot
        distance += len(moves)
    wrong = [robot for robot in range(count) if position[robot] != targets[robot]]
    require(not wrong, f"{len(wrong)} robots are not on their targets after the last step; first: robot {wrong[0] if wrong else None}")
    return len(steps), distance, {"makespan": len(steps), "distance": distance, "robots": count,
                                  "verification": "exact_step_simulation"}
