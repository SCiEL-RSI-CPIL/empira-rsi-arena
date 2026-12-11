# Coordinated motion planning, total distance: CG:SHOP 2021 instance small_free_001_10x10_40_40

**Source collection:** [Open competitions and challenge series: source-based research tasks](../../papers/science-competitions.md)\
**Task id:** `competition-cgshop-2021-motion-planning-small-free-001`\
**Protocol:** `recreated_verified`\
**Direction:** minimize\

## Task

Coordinated Motion Planning, the problem of the CG:SHOP 2021 challenge, on the challenge instance small_free_001_10x10_40_40: 40 unit-square robots on the integer grid, each with a start cell and a target cell inside a 10 x 10 box, and no obstacles. In every time step each robot stays or moves to an adjacent cell (north, south, east or west); robots may never overlap, also during the motion, so a robot may enter a cell only if it is empty or its robot leaves it in the same direction in the same step. Find a plan that brings every robot to its target and minimizes the total distance travelled, the number of single-robot moves (the challenge's second objective; its first is the makespan).

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

plan(starts, targets, obstacles) -> list of parallel motion steps. starts, targets and obstacles are lists of (x, y) integer cells; robot i must go from starts[i] to targets[i]. A step is a dict {robot index: 'N' | 'S' | 'E' | 'W'} naming the robots that move one cell in that step (N is +y, E is +x); at most 100000 steps. Rules of the challenge: a robot moves at most once per step; no robot enters an obstacle; no two robots enter the same cell; a robot may enter a cell that is occupied at the start of the step only if the robot there moves in the same direction in the same step (so swaps are impossible); robots may leave the bounding box of the instance. After the last step every robot must be on its target. Score: the total distance, the number of single-robot moves over all steps, minimized; the makespan (number of steps) is reported too. The instance file is read from the prepared data directory and its SHA-256 is checked before every evaluation.

## State of the art

The best known plan for small_free_001_10x10_40_40 travels a total distance of 268 (in 61 steps). It is the solution with the smallest total distance for this instance in the organisers' CG:SHOP Instances Collection, with origin 'CG:SHOP 2021' (the team is not named). The sum of the Manhattan distances between starts and targets is 266, so the optimum is 266, 267 or 268.

Reference value: best known value `268` (reviewed 2026-12-12).

- [CG:SHOP Instances Collection: solutions of instance small_free_001_10x10_40_40 (coordinated motion planning)](https://cgshop.ibr.cs.tu-bs.de/bip-api/min_makespan_mapf/instances/small_free_001_10x10_40_40/solutions?limit=200&sort=energy), CG:SHOP organisers, TU Braunschweig (2021)
- [CG:SHOP 2021: Coordinated Motion Planning (announcement and instance format)](https://cgshop.ibr.cs.tu-bs.de/competition/cg-shop-2021/), S. Fekete, P. Keldenich, D. Krupke, J. Mitchell (2021)

Parameters: `{"instance": "small_free_001_10x10_40_40", "data": "cgshop2021_small_free_001_10x10_40_40.json", "sha256": "55c5b23f208319de06082e52c56c1b83b586aec6fab68501ec254ee65c2498fc", "robots": 40, "obstacles": 0, "best_known": 268, "lower_bound": 266}`

## Labels

Scientific contribution: `method` (tier 2); artifact `construction`, domain `combinatorial_optimisation`, data `public_benchmark`, verification `exact`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `optimization`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- Independent exact simulation of the challenge's motion rules; the score is the challenge's second objective (total distance) on one instance, not the challenge's relative score over 203 instances. The best solution published by the organisers was scored with this evaluator and reproduces the published value exactly (validation/human-results/competitions.json). The instance comes from the organisers' CG:SHOP Instances Collection (fetched and pinned by scripts/prepare_competitions.py, not redistributed). Unit tests check hand-made plans, including a move into a cell that is vacated in the same direction, and reject swaps, collisions, obstacle entries and unfinished plans.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `file:data/competitions/cgshop2021_small_free_001_10x10_40_40.json`

## Sources

- benchmark: https://cgshop.ibr.cs.tu-bs.de/competition/cg-shop-2021/ (CG:SHOP 2021 (20 Nov 2020 to 15 Feb 2021): tabs Announcement (problem statement and the two objectives, makespan and total distance) and Instance Format (instance encoding and the three conditions on a parallel motion step); read 2026-12-12.)
- benchmark: https://cgshop.ibr.cs.tu-bs.de/bip-api/min_makespan_mapf/instances/small_free_001_10x10_40_40/solutions?limit=200&sort=energy (Solution listing of instance small_free_001_10x10_40_40 in the organisers' instance collection: 13 solutions with makespan and total distance ('energy'); smallest total distance 268 (makespan 61), smallest makespan 13; read 2026-12-12.)
- benchmark: https://cgshop.ibr.cs.tu-bs.de/instances/ (CG:SHOP Instances Collection of the organisers (TU Braunschweig, Algorithms Division); its public interface is documented at https://cgshop.ibr.cs.tu-bs.de/bip-api/docs; instance and solution files are static files under /bip-api/static/.)

## Limitations

- One challenge instance (of the 203 in the organisers' collection) is scored by its total distance; the challenge ranked teams over all instances, separately for makespan and total distance.
- The record is the smallest total distance among the solutions of the organisers' instance collection as read on 2026-12-12; the collection does not name the team. The sum of the Manhattan distances from start to target, 266, is a lower bound, so the record is within 2 of the optimum; whether 266 or 267 can be reached is open as far as this review knows.
- The instance file is fetched by scripts/prepare_competitions.py and pinned by SHA-256; the site states no licence, so the file is not redistributed.
- At most 100,000 steps are accepted. The seed (one robot at a time, by way of a private row above the box) travels 2264.
- The record solution is public, so a candidate can reproduce the record by embedding it; the score measures the returned object, not the search that produced it, and only a strictly better score than the best known value is a new result.
- Candidate Python runs inside the evaluator process as trusted research code; the evaluator recomputes every property of the returned object exactly and trusts nothing the candidate reports.
