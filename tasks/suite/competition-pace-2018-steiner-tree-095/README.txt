# Steiner tree: PACE 2018 heuristic track, instance 095

**Source collection:** [Open competitions and challenge series: source-based research tasks](../../papers/science-competitions.md)\
**Task id:** `competition-pace-2018-steiner-tree-095`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

The Steiner tree problem in graphs as posed by the PACE 2018 challenge, on instance 095 of its heuristic track: an undirected graph with 512 vertices and 2304 edges of weight 1, of which 256 vertices are terminals. Find a tree, a subgraph of the graph, that contains all terminals and has the smallest total edge weight.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

solve(n, edges, terminals) -> list of edges (u, v) of the graph. The vertices are 1..n, edges is the list of (u, v, weight) triples of the instance with positive integer weights, and terminals is the list of terminal vertices; all are passed as copies. Valid when every returned pair is an edge of the graph (either orientation), no edge is repeated, and the edges form one tree (connected and without a cycle) that contains every terminal. Score: the sum of the weights of the returned edges, an exact integer, minimized. The instance file is read from the prepared data directory and its SHA-256 is checked before every evaluation.

## State of the art

The best known Steiner tree of PACE 2018 heuristic-track instance 095 has weight 292: the organisers' table of bounds gives the upper bound 292 and the lower bound 287, so the optimum is open. SteinLib lists the same best known value, 292 with the optimum unknown, for its instance hc9u, which has the same numbers of vertices, edges and terminals. The table does not name who found the tree.

Reference value: best known value `292` (reviewed 2026-12-12).

- [Steiner Tree - PACE 2018 Instances (track3.csv)](https://github.com/PACE-challenge/SteinerTree-PACE-2018-instances/blob/4df73cea9c311faea7d03e6d6bffa8733c34a1aa/track3.csv), E. Bonnet, F. Sikora (PACE 2018 programme committee) (2018)
- [SteinLib Testdata Library, test set PUC](https://steinlib.zib.de/showset.php?PUC), Konrad-Zuse-Zentrum fuer Informationstechnik Berlin (page maintained by T. Koch) (2015)

Parameters: `{"instance": "instance095", "data": "pace2018_track3_instance095.gr", "sha256": "71498db7f1145d1bcc21a09ddb8e2a2628282b196651aa15ee372d7e91599c94", "vertices": 512, "edges": 2304, "terminals": 256, "best_known": 292, "lower_bound": 287}`

## Labels

Scientific contribution: `method` (tier 2); artifact `construction`, domain `combinatorial_optimisation`, data `public_benchmark`, verification `exact`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `optimization`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- Independent exact checker (edge membership, acyclicity and connectivity by union-find, integer weight) for the challenge's .gr format; one instance is scored by its weight, not by the challenge's mean ratio over the hidden instances. The organisers publish bounds but no solution for this instance, so the checker is verified on the statement's example graph, on brute-force optima of small random graphs and on invalid outputs (tests/test_science_competitions.py), and the recorded bounds are compared with the organisers' table and with SteinLib (validation/human-results/competitions.json). The instance is in the public domain (CC0) and is fetched and pinned by scripts/prepare_competitions.py.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `file:data/competitions/pace2018_track3_instance095.gr`

## Sources

- benchmark: https://pacechallenge.org/2018/steiner-tree/ (PACE 2018, Steiner Tree: problem statement, Track 3 (heuristic: 30 minutes per instance, ranking by the mean ratio of the solution value to the optimum or best known upper bound), Appendix A (graph format with the example graph), Appendix B (output format) and Appendix C (validity checker); read 2026-12-12.)
- repository: https://github.com/PACE-challenge/SteinerTree-PACE-2018-instances/tree/4df73cea9c311faea7d03e6d6bffa8733c34a1aa (Instances of the challenge (CC0 1.0): Track3/instance095.gr and track3.csv, the organisers' table of lower and upper bounds of the heuristic-track instances (row instance095.gr: lower 287, upper 292); the README says the bounds are equal when the optimum is known.)
- benchmark: https://steinlib.zib.de/showset.php?PUC (SteinLib test set PUC: instance hc9u with 512 vertices, 2304 edges and 256 terminals, the sizes of the PACE instance; value 292 printed in italics (optimum not known, best known upper bound); page last updated 2015; read 2026-12-12.)

## Limitations

- One public instance of the heuristic track (odd-numbered instances were public, even-numbered hidden) is scored by the weight of the tree; the challenge ranked solvers on the hidden instances by the mean ratio to the optimum or best known upper bound, with 30 minutes per instance.
- The record is the upper bound of the organisers' table (2018); SteinLib lists the same value for its instance hc9u, which has the same size (that the two are the same graph was not checked beyond the sizes and the regular degree 9). Results published after 2018 were not searched systematically, so a better tree may be known; compare with current literature before claiming a new result.
- The organisers publish no solution for this instance, so the record value itself was not replayed; the checker is verified on the statement's example, on brute-force optima of small graphs and on invalid outputs.
- The seed (shortest-path heuristic) has weight 383.
- Candidate Python runs inside the evaluator process as trusted research code; the evaluator recomputes every property of the returned object exactly and trusts nothing the candidate reports.
