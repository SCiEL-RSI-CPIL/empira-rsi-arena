# Max-cut, G-set G47

**Task id:** `gset-maxcut-g47`\
**Status:** requires_setup\
**Direction:** maximize\
**Family:** `maxcut` (suite/_lib/arnew)\
**Areas:** optimization, physics, theoretical computer science, systems and hardware

## Task

Partition the 1000 vertices of the G-set graph G47 into two sides so that the total weight of the edges whose endpoints are on different sides is as large as possible (max-cut). The graph is undirected and has 9990 edges, each given once; every edge has weight 1.

## Candidate interface

solve(n, edges) -> sequence of n integers, each 0 or 1: the side of every vertex. edges is an int64 array with one row (i, j, w) per edge, vertices numbered from 0. Score: total weight of the edges whose endpoints are on different sides, maximized.

## The instance

G-set graph G47: a sparse random graph of density 2 percent (1000 vertices, 9990 edges, all weights 1, average degree 20.0); the weight of a cut is the sum of the weights of edges whose endpoints lie on different sides.

## Why it matters

**Problem:** Find a partition of the vertices of the G-set graph G47 into two sides that maximises the total weight of the edges between the sides (max-cut).

Max-cut asks for the heaviest cut of a weighted graph and is NP-hard. It is equivalent to finding a ground state of an Ising spin glass without external field, and it models via minimisation in circuit layout; its semidefinite relaxation gave one of the best-known approximation algorithms. The G-set graphs (800 to 20,000 vertices) have been a standard test bed for heuristics and Ising machines for about 25 years, and for the large sparse graphs a better cut is a better solution of an open or unproven instance.

Papers whose main objective is this problem (the evidence for `important_to_science`):

- [An Application of Combinatorial Optimization to Statistical Physics and Circuit Layout Design](https://doi.org/10.1287/opre.36.3.493): Reduce spin-glass ground states and via minimisation in circuit layout to max-cut and solve the resulting instances with a cutting-plane algorithm. States why max-cut matters (spin-glass ground states, layout); the task scores the max-cut weight of the G-set graph G47, with a heuristic instead of a cutting-plane method.
- [Improved approximation algorithms for maximum cut and satisfiability problems using semidefinite programming](https://doi.org/10.1145/227683.227684): Give a randomised approximation algorithm for max-cut based on a semidefinite programming relaxation. Introduces the semidefinite relaxation that bounds and approximates the quantity the task maximises; the task has no guarantee requirement.
- [Rank-Two Relaxation Heuristics for MAX-CUT and Other Binary Quadratic Programs](https://doi.org/10.1137/S1052623400382467): Develop fast rank-two relaxation heuristics for large max-cut instances and compare them with semidefinite programming codes. A heuristic for large max-cut graphs of the kind the task poses; the task asks for a better cut on one fixed graph. The paper's use of the G-set files was not read.
- [Breakout Local Search for the Max-Cutproblem](https://doi.org/10.1016/j.engappai.2012.09.001): Design a breakout local search heuristic for max-cut and report improved cuts on benchmark graphs. A heuristic whose main objective is the cut weight the task scores on G-set graphs. The title is as Crossref spells it; its tables were read on 2026-12-12 in the author-accepted version (the publisher page was blocked).

## Record

Best known cut 6657, not proven optimal (smallest published upper bound 8075). Reported by Benlic and Hao 2013, Ma and Hao 2017 and Goudet, Goeffon and Hao 2024; this task's verifier replayed it on this instance file from the solutions published by Benlic and Hao 2013 and Ma and Hao 2017 (checked 2026-12-12).

**Record validation:** reproduced. published solutions of Benlic and Hao 2013 and Ma and Hao 2017 evaluated by our verifier = 6657; 6 of the works read on 2026-12-12 state 6657, 3 of them as their own result or solution; not proven optimal: the smallest upper bound in a source read is 8075 (Gurobi 9.5 ILP upper bound (two 30-minute runs), Garvardt et al. 2024, Table 3 (c = 2)). Note: Kochenberger et al. 2013 print 6665 for their tabu search; it is read as a misprint of 6656 and not taken: Benlic and Hao 2013 list 6656 as the best value before their paper, Ma and Hao 2017 list 6656 for that algorithm, and no later work reports more than 6657.

## Data and requirements

G-set file G47 from https://web.stanford.edu/~yyye/yyye/Gset/G47

Requires: `py:numpy`, `file:data/arnew/gset/G47`. Run `python3 scripts/new_open_problems/prepare_new_data.py --family gset` for the data (see that script; nothing is downloaded without `--yes`).

## Limitations

- Specialised solvers (breakout local search, simulated bifurcation, GES-PR) are strong on this set.
- The data file digest is not pinned until scripts/new_open_problems/prepare_new_data.py has fetched it.
- A record is the best published value that could be confirmed (see "Record validation" above and VALIDITY.md), not a proof that nothing better exists; read the source again before claiming an improvement.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value that is maximised), `score` (the task metric in its own direction), `valid` and `error`.
