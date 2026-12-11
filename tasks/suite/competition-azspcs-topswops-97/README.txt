# Topswops with 97 cards (Al Zimmermann's Programming Contests)

**Source collection:** [Open competitions and challenge series: source-based research tasks](../../papers/science-competitions.md)\
**Task id:** `competition-azspcs-topswops-97`\
**Protocol:** `recreated_verified`\
**Direction:** maximize\

## Task

Order a deck of the cards 1 to 97 so that the Topswops process runs as long as possible: while the top card k is not 1, reverse the order of the top k cards. The score is the number of reversals performed before card 1 reaches the top. The problem was proposed by John Conway in 1973; 97 is the largest of the 25 deck sizes of Al Zimmermann's Topswops contest (2010-2011).

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

construct(n) -> list of n integers, a deck of the cards 1..n listed from the top (each card exactly once); the evaluator passes this task's n. The deck is played by the Topswops rule: while the top card k is not 1, the order of the top k cards is reversed. Score: the number of reversals until card 1 is on top, maximized; it is counted by exact simulation.

## State of the art

The best known 97-card deck needs 15,008 reversals. Jarek Wroblewski submitted it on 13 Jan 2011 during Al Zimmermann's Topswops contest, which he won (Tomas Rokicki was second); the final report prints two such decks. The report also lists the improvements received after the contest (for 43, 61, 71, 73 and 89 cards, the last one in 2015) and none for 97 cards as of 2026-12-12. No optimality proof exists for this deck size.

Reference value: best known value `15008` (reviewed 2026-12-12).

- [Al Zimmermann's Programming Contests: Topswops, Final Report](https://azspcs.com/Contest/Cards/FinalReport), Al Zimmermann (organiser) (2011)
- [OEIS A000375: Topswops (1)](https://oeis.org/A000375), OEIS Foundation (2026)

Parameters: `{"n": 97, "best_known": 15008}`

## Labels

Scientific contribution: `open_problem` (tier 1); artifact `construction`, domain `mathematics`, data `none`, verification `exact`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `mathematics`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- Independent exact simulation of the contest's rule; the raw score of one deck size is scored, not the contest's sum of relative scores over 25 deck sizes. The best solution published by the organisers was scored with this evaluator and reproduces the published value exactly (validation/human-results/competitions.json). All 38 decks printed in the contest's final report (the best decks of the 25 deck sizes and the improvements submitted after the contest) replay to their published scores (tests/test_science_competitions.py, when the report is in the cache). Unit tests check the statement's worked example (10 reversals), exhaustive maxima for n <= 8 against OEIS A000375 and invalid decks.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`

## Sources

- benchmark: https://azspcs.com/Contest/Cards (Al Zimmermann's Programming Contests, Topswops (ended 12 Feb 2011), Description: the task, the 25 deck sizes (the primes below 100), the raw score of a deck (its number of reversals) and the contest score (sum over deck sizes of raw score divided by the best raw score submitted); read 2026-12-12.)
- benchmark: https://azspcs.com/Contest/Cards/FinalReport (Final report: winners (Jarek Wroblewski, Tomas Rokicki), the best score and the best decks of every deck size, and the improvements received after the contest; 97 cards: 15008 (Jarek Wroblewski, 13 Jan 2011), two decks printed, no later improvement listed; read 2026-12-12.)
- benchmark: https://oeis.org/A000375 (OEIS A000375 (Topswops, maximum number of steps): terms for n = 1..21 (0, 1, 2, 4, 7, 10, 16, 22, 30, 38, 51, 65, 80, 101, 113, 139, 159, 191, 221, 249, 282) and lower bounds for n = 22 and 23; no entry for n = 97; read 2026-12-12.)

## Limitations

- One deck size (97 cards) is scored by its raw score; the contest ranked entrants by the sum over 25 deck sizes of raw score divided by the best raw score, which cannot be recomputed for a single candidate.
- The record is the organiser's final report as read on 2026-12-12, which keeps listing improvements submitted after the contest; results published elsewhere since 2011 were not searched, and no proof of optimality exists for 97 cards (OEIS A000375 lists exact maxima only for small decks).
- The seed (random restarts and a short swap hill climb with a fixed random seed) scores 756.
- The record solution is public, so a candidate can reproduce the record by embedding it; the score measures the returned object, not the search that produced it, and only a strictly better score than the best known value is a new result.
- Candidate Python runs inside the evaluator process as trusted research code; the evaluator recomputes every property of the returned object exactly and trusts nothing the candidate reports.
