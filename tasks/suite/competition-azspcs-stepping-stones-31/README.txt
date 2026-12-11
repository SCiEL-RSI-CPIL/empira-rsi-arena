# Stepping Stones with 31 ones (Al Zimmermann's Programming Contests)

**Source collection:** [Open competitions and challenge series: source-based research tasks](../../papers/science-competitions.md)\
**Task id:** `competition-azspcs-stepping-stones-31`\
**Protocol:** `recreated_verified`\
**Direction:** maximize\

## Task

The Stepping Stones puzzle of Thomas Ladouceur and Jeremy Rebenstock on an unbounded square grid: place 31 ones in any cells, then place the numbers 2, 3, ..., m in order so that, when k is placed, its eight neighbouring cells sum to k. The score is m, the largest number placed. The largest possible m is the sequence OEIS A337663, whose exact values are known only for a few small numbers of ones; 31 is the largest of the 25 sizes of Al Zimmermann's Stepping Stones contest (2022).

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

construct(n) -> grid: a list of rows, each a list of nonnegative integers; 0 is an empty cell and rows may have different lengths (missing cells are empty); at most 250000 cells. The evaluator passes this task's n. The grid must hold exactly n ones and the numbers 2, 3, ..., m once each, and for every k from 2 to m the eight neighbours of the cell holding k that hold a smaller number must sum to k (the numbers are placed in order, so these are the cells filled when k is placed). Score: m, the largest number, maximized.

## State of the art

The best known grid with 31 ones reaches m = 277. David Spencer submitted it on 5 Nov 2022, the day Al Zimmermann's Stepping Stones contest ended; the final report lists it among the improvements received after the contest. The best grid of the contest itself reached 276 (Rafaël Bocquet, 14 Oct 2022; Bocquet won the contest). The report lists no later improvement for n = 31 as of 2026-12-12, while other sizes were improved as late as 2026. The exact maximum (OEIS A337663) is known only for n <= 6.

Reference value: best known value `277` (reviewed 2026-12-12).

- [Al Zimmermann's Programming Contests: Stepping Stones, Final Report](https://azspcs.com/Contest/SteppingStones/FinalReport), Al Zimmermann (organiser) (2022)
- [OEIS A337663: Solution to stepping stone puzzle if we start with n 1's](https://oeis.org/A337663), OEIS Foundation (2026)

Parameters: `{"n": 31, "best_known": 277}`

## Labels

Scientific contribution: `open_problem` (tier 1); artifact `construction`, domain `mathematics`, data `none`, verification `exact`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `mathematics`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- Independent exact check of every neighbour sum; the raw score of one n is scored, not the contest's sum of relative scores over n = 7..31. The best solution published by the organisers was scored with this evaluator and reproduces the published value exactly (validation/human-results/competitions.json). All 83 grids printed in the contest's final report replay to their published scores (tests/test_science_competitions.py, when the report is in the cache). Unit tests check the statement's worked example (n = 2, m = 16) and reject wrong sums, gaps, repeats and wrong numbers of ones.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`

## Sources

- benchmark: https://azspcs.com/Contest/SteppingStones (Al Zimmermann's Programming Contests, Stepping Stones (ended 5 Nov 2022), Description: the puzzle, the 25 problems n = 7..31, the submission format, the raw score (the value of the last integer placed) and the contest score (sum over n of raw score divided by the best raw score); read 2026-12-12.)
- benchmark: https://azspcs.com/Contest/SteppingStones/FinalReport (Final report: winners (Rafaël Bocquet; Spencer / Spencer), the best score and the best grids for every n, and the improvements received after the contest; n = 31: 276 in the contest (Rafaël Bocquet, 14 Oct 2022), 277 afterwards (David Spencer, 5 Nov 2022), grids printed; read 2026-12-12.)
- benchmark: https://oeis.org/A337663 (OEIS A337663 (stepping stone puzzle): definition, exact values 1, 16, 28, 38, 49, 60 for n = 1..6, general bounds, and the note that the contest produced the lower bounds for larger n; read 2026-12-12.)

## Limitations

- One problem (n = 31) is scored by its raw score; the contest ranked entrants by the sum over n = 7..31 of raw score divided by the best raw score.
- The record is the organiser's final report as read on 2026-12-12, which keeps listing improvements submitted after the contest (for other n as late as 2026); other sources were not searched. The exact maximum is known only for n <= 6 (OEIS A337663), so the record is a lower bound of unknown quality.
- The grid is limited to 250,000 cells in total, far more than any known solution uses.
- The seed (random layouts of the ones with a fixed random seed, each grown greedily) scores 24.
- The record solution is public, so a candidate can reproduce the record by embedding it; the score measures the returned object, not the search that produced it, and only a strictly better score than the best known value is a new result.
- Candidate Python runs inside the evaluator process as trusted research code; the evaluator recomputes every property of the returned object exactly and trusts nothing the candidate reports.
