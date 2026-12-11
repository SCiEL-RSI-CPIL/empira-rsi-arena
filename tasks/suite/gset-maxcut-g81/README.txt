# Max-cut, G-set G81

**Task id:** `gset-maxcut-g81`\
**Status:** requires_setup\
**Direction:** maximize\
**Family:** `maxcut` (suite/_lib/arnew)\
**Areas:** optimization, physics, theoretical computer science, systems and hardware

## Task

Partition the 20000 vertices of the G-set graph G81 into two sides so that the total weight of the edges whose endpoints are on different sides is as large as possible (max-cut). The graph is undirected and has 40000 edges, each given once; every edge has weight 1 or -1, and an edge of weight -1 that is cut lowers the total.

## Candidate interface

solve(n, edges) -> sequence of n integers, each 0 or 1: the side of every vertex. edges is an int64 array with one row (i, j, w) per edge, vertices numbered from 0. Score: total weight of the edges whose endpoints are on different sides, maximized.

## The instance

G-set graph G81: a two-dimensional toroidal grid graph (4-regular, 20000 vertices, 40000 edges, weights +1 and -1); the weight of a cut is the sum of the weights of edges whose endpoints lie on different sides.

## Why it matters

**Problem:** Find a partition of the vertices of the G-set graph G81 into two sides that maximises the total weight of the edges between the sides (max-cut).

Max-cut asks for the heaviest cut of a weighted graph and is NP-hard. It is equivalent to finding a ground state of an Ising spin glass without external field, and it models via minimisation in circuit layout; its semidefinite relaxation gave one of the best-known approximation algorithms. The G-set graphs (800 to 20,000 vertices) have been a standard test bed for heuristics and Ising machines for about 25 years, and for the large sparse graphs a better cut is a better solution of an open or unproven instance.

Papers whose main objective is this problem (the evidence for `important_to_science`):

- [An Application of Combinatorial Optimization to Statistical Physics and Circuit Layout Design](https://doi.org/10.1287/opre.36.3.493): Reduce spin-glass ground states and via minimisation in circuit layout to max-cut and solve the resulting instances with a cutting-plane algorithm. States why max-cut matters (spin-glass ground states, layout); the task scores the max-cut weight of the G-set graph G81, with a heuristic instead of a cutting-plane method.
- [Improved approximation algorithms for maximum cut and satisfiability problems using semidefinite programming](https://doi.org/10.1145/227683.227684): Give a randomised approximation algorithm for max-cut based on a semidefinite programming relaxation. Introduces the semidefinite relaxation that bounds and approximates the quantity the task maximises; the task has no guarantee requirement.
- [Rank-Two Relaxation Heuristics for MAX-CUT and Other Binary Quadratic Programs](https://doi.org/10.1137/S1052623400382467): Develop fast rank-two relaxation heuristics for large max-cut instances and compare them with semidefinite programming codes. A heuristic for large max-cut graphs of the kind the task poses; the task asks for a better cut on one fixed graph. The paper's use of the G-set files was not read.
- [Breakout Local Search for the Max-Cutproblem](https://doi.org/10.1016/j.engappai.2012.09.001): Design a breakout local search heuristic for max-cut and report improved cuts on benchmark graphs. A heuristic whose main objective is the cut weight the task scores on G-set graphs. The title is as Crossref spells it; its tables were read on 2026-12-12 in the author-accepted version (the publisher page was blocked).
- [Performance report of heuristic algorithm that cracked the largest Gset Ising problems (G81 cut=14060)](https://arxiv.org/abs/2505.18508): Report a heuristic (Cosm) that reaches higher cuts than previously reported on the large G-set graphs G72, G77 and G81. Credited with the cut weight stored for G81; the task asks for a cut at least as heavy on the same graph.

## Record

Best known cut 14060, proven optimal according to the upper bound of Glass and Feder 2026 and the Gurobi run reported by Zick, Shukla and Marakov 2026; the record cannot be improved, only matched (the evaluator's beats_best_known stays false). Reported by Zick 2025, Glass and Feder 2026 and Zick, Shukla and Marakov 2026; this task's verifier replayed it on this instance file from the solutions published by Zick 2025 and Glass and Feder 2026 (checked 2026-12-12).

**Record validation:** reproduced. published solutions of Zick 2025 and Glass and Feder 2026 evaluated by our verifier = 14060; 6 of the works read on 2026-12-12 state 14060, 3 of them as their own result or solution; optimality (cited, not re-run here): Glass and Feder 2026, Table 1: upper bound 14060 equals the cut; optimality (cited, not re-run here): Zick, Shukla, Marakov 2026, Section 4.2: Gurobi 12.0.3 certifies 14060 as optimal.

## Data and requirements

G-set file G81 from https://web.stanford.edu/~yyye/yyye/Gset/G81

Requires: `py:numpy`, `file:data/arnew/gset/G81`. Run `python3 scripts/new_open_problems/prepare_new_data.py --family gset` for the data (see that script; nothing is downloaded without `--yes`).

## Limitations

- For the three large toroidal graphs G72, G77 and G81 the stored cuts are proven optimal according to the sources cited in the first note, so a result here can match them but not exceed them.
- The data file digest is not pinned until scripts/new_open_problems/prepare_new_data.py has fetched it.
- A record is the best published value that could be confirmed (see "Record validation" above and VALIDITY.md), not a proof that nothing better exists; read the source again before claiming an improvement.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value that is maximised), `score` (the task metric in its own direction), `valid` and `error`.
