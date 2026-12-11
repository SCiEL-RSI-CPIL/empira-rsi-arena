# Minimum partition into plane subgraphs: CG:SHOP 2022 instance rvisp3499

**Source collection:** [Open competitions and challenge series: source-based research tasks](../../papers/science-competitions.md)\
**Task id:** `competition-cgshop-2022-plane-partition-rvisp3499`\
**Protocol:** `recreated_verified`\
**Direction:** minimize\

## Task

Minimum Partition into Plane Subgraphs, the problem of the CG:SHOP 2022 challenge, on the challenge instance rvisp3499: a straight-line graph with 207 vertices at integer coordinates and 3499 edges. Colour the edges with as few colours as possible so that no two edges of the same colour intersect, where two edges intersect when they share a point that is not a common endpoint. Each colour class is then a plane subgraph; equivalently, the intersection graph of the segments is coloured.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

solve(points, edges) -> list of m nonnegative integers, the colour of every edge in the order given. points is an int64 NumPy array of shape (n, 2) with the vertex coordinates and edges an int64 array of shape (m, 2) with vertex indices, both passed as copies. Edges are straight segments. Valid when no two edges of the same colour intersect, where two edges intersect if they have a common point that is not a common endpoint (a crossing, an endpoint of one inside the other, or a collinear overlap); every pair inside every colour class is tested with exact integer arithmetic. Score: the number of distinct colours used, minimized. The instance file is read from the prepared data directory and its SHA-256 is checked before every evaluation.

## State of the art

The best known colouring of rvisp3499 uses 32 colours. It is the best solution of this instance in the organisers' CG:SHOP Instances Collection, whose file states the origin 'CG:SHOP 2022 Competition' (the team is not named; the team Shadoks had the best solution on all 225 instances in the final ranking). A clique of 29 pairwise intersecting edges, found here, shows that at least 29 colours are needed; no optimality proof for 32 is known to this review.

Reference value: best known value `32` (reviewed 2026-12-12).

- [CG:SHOP Instances Collection: solutions of instance rvisp3499 (Minimum Plane Subgraph Partition)](https://cgshop.ibr.cs.tu-bs.de/bip-api/min_plane_subgraph_partition/instances/rvisp3499/solutions?limit=200&sort=value), CG:SHOP organisers, TU Braunschweig (2022)
- [CG:SHOP 2022: Minimum Partition into Plane Subgraphs (announcement, rules, instance format, ranking)](https://cgshop.ibr.cs.tu-bs.de/competition/cg-shop-2022/), S. Fekete, P. Keldenich, D. Krupke, S. Schirra (2022)

Parameters: `{"instance": "rvisp3499", "data": "cgshop2022_rvisp3499.json", "sha256": "da4e36dc4de7b37900208af7aa26807445ab36db7e040cd786da85eadbd849c0", "points": 207, "edges": 3499, "best_known": 32, "lower_bound": 29}`

## Labels

Scientific contribution: `method` (tier 2); artifact `construction`, domain `combinatorial_optimisation`, data `public_benchmark`, verification `exact`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `optimization`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- Independent exact checker of the challenge's intersection rule (64-bit integer orientation tests; coordinates are below 2^30 in absolute value). The best solution published by the organisers was scored with this evaluator and reproduces the published value exactly (validation/human-results/competitions.json). The instance comes from the organisers' CG:SHOP Instances Collection and is fetched by scripts/prepare_competitions.py and pinned by SHA-256 (no licence is stated, so it is not redistributed). Unit tests compare the intersection test with exact rational arithmetic on random and degenerate segment pairs and reject colourings with a crossing.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `file:data/competitions/cgshop2022_rvisp3499.json`

## Sources

- benchmark: https://cgshop.ibr.cs.tu-bs.de/competition/cg-shop-2022/ (CG:SHOP 2022 (19 Sep 2021 to 19 Jan 2022): tabs Announcement (problem statement, 225 instances), Rules (score 0.95^d for a solution d percent above the best submitted number of colours), Instance Format (instance and solution encoding; the definition of intersecting edges) and Ranking (Shadoks first with 225.0); read 2026-12-12.)
- benchmark: https://cgshop.ibr.cs.tu-bs.de/bip-api/min_plane_subgraph_partition/instances/rvisp3499/solutions?limit=200&sort=value (Solution listing of instance rvisp3499 in the organisers' instance collection: two solutions, objectives 32 and 178; the solution file with objective 32 states the origin 'CG:SHOP 2022 Competition'; read 2026-12-12.)
- benchmark: https://cgshop.ibr.cs.tu-bs.de/instances/ (CG:SHOP Instances Collection of the organisers (TU Braunschweig, Algorithms Division); its public interface is documented at https://cgshop.ibr.cs.tu-bs.de/bip-api/docs; instance and solution files are static files under /bip-api/static/.)

## Limitations

- One of the 225 challenge instances is scored by its number of colours; the challenge ranked teams by the sum over all instances of 0.95^d, with d the percentage above the best submitted number of colours.
- The record is the best solution of the organisers' instance collection as read on 2026-12-12; the collection does not name the team. Whether 32 colours are optimal is not known to this review: a clique of 29 pairwise intersecting edges, found by a randomised greedy search and checked in the unit tests, proves that at least 29 colours are needed.
- The instance file is fetched by scripts/prepare_competitions.py and pinned by SHA-256; the evaluator refuses a file with another digest. The site states no licence, so the file is not redistributed.
- The seed (greedy colouring, edges with the most conflicts first) uses 47 colours.
- The record solution is public, so a candidate can reproduce the record by embedding it; the score measures the returned object, not the search that produced it, and only a strictly better score than the best known value is a new result.
- Candidate Python runs inside the evaluator process as trusted research code; the evaluator recomputes every property of the returned object exactly and trusts nothing the candidate reports.
