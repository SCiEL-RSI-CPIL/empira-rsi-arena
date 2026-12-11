# M4 forecasting competition: the 359 weekly series

**Source collection:** [Open competitions and challenge series: source-based research tasks](../../papers/science-competitions.md)\
**Task id:** `competition-m4-weekly`\
**Protocol:** `recreated_verified`\
**Direction:** minimize\

## Task

Forecast the next 13 observations of each of the 359 weekly time series of the M4 forecasting competition from its history (80 to 2597 observations, all positive). The score is the competition's overall weighted average OWA: the mean of the symmetric mean absolute percentage error (sMAPE) and of the mean absolute scaled error (MASE), each divided by its value for the competition's Naive2 benchmark, which for these series is the forecast that repeats the last observation. Lower is better; the naive forecast scores 1. The 13 future values of every series are not given to the forecaster.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

forecast(series, horizon) -> list of forecasts, one per series in the order given, each a list of horizon floats for the next horizon observations. series is a list of lists of floats (the training part of every series, oldest value first; lengths differ). The function is called once in a child process with one thread and about 50 s; it cannot read files outside the Python installation, start processes or use the network, and NumPy, SciPy and scikit-learn can be imported. Forecasts must be finite numbers of absolute value at most 1e12. Score: the overall weighted average OWA = (sMAPE / sMAPE_naive + MASE / MASE_naive) / 2 against the test part of the series, which the candidate never receives, minimized. sMAPE is the mean of 200 * |y - f| / (|y| + |f|) and MASE the mean of |y - f| divided by the series' mean absolute first difference in the training part, both over all forecasts of all series; the naive reference repeats the last observation.

## State of the art

The best weekly result of the M4 competition is OWA 0.739: submission 235 (S. Darin and E. Stellwagen, Business Forecast Systems, Forecast Pro; a statistical method) has sMAPE 6.582 and MASE 2.107 on the 359 weekly series against 9.161 and 2.777 for Naive2, which the organisers' workbook turns into OWA 0.738606 from the rounded values. Its published forecasts score 0.7385331263562365 with this evaluator, which is the reference value. The overall winner of the competition (submission 118, S. Smyl) has OWA 0.851 on the weekly series.

Reference value: best known value `0.7385331263562365` (reviewed 2026-12-12).

- [M4 competition: Evaluation and Ranks (workbook of the organisers)](https://github.com/Mcompetitions/M4-methods/blob/6c1067e5a57161249b17289a565178dc7a3fb3ca/Evaluation%20and%20Ranks.xlsx), S. Makridakis, E. Spiliotis, V. Assimakopoulos (M4 team) (2018)
- [M4 competition: point forecasts of submission 235](https://github.com/Mcompetitions/M4-methods/blob/6c1067e5a57161249b17289a565178dc7a3fb3ca/Point%20Forecasts/submission-235.rar), S. Darin, E. Stellwagen (2018)

Parameters: `{"subset": "Weekly", "data": "m4_weekly.json", "sha256": "baff8b948cd7f2baa1558d6af6f45607ced7a51317b610a61512dd294c6e7dc8", "series": 359, "horizon": 13, "best_known": 0.7385331263562365, "tolerance": 1e-09, "best_submission": "235", "best_published": [6.582, 2.107], "naive2_published": [9.161, 2.777]}`

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `machine_learning`, data `real_measurements`, verification `sampled`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `machine_learning`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- Independent implementation of the competition's sMAPE, MASE and OWA for series of frequency 1 (the weekly series), where the competition's Naive2 benchmark is the last observation. The candidate is called in a child process (chem_sandbox) that receives only the public inputs; it cannot read the prepared data directory or the repository, start processes or open sockets, and runs on one thread. The best solution published by the organisers was scored with this evaluator and reproduces the published value exactly (validation/human-results/competitions.json). The organisers' Naive2 forecasts score sMAPE 9.161 and MASE 2.777 and the forecasts of the best weekly submission 6.582 and 2.107, the values of the organisers' evaluation workbook to its three decimals (tests/test_science_competitions.py, when the files are in the cache). The data are fetched and pinned by scripts/prepare_competitions.py and are not redistributed.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `file:data/competitions/m4_weekly.json`

## Sources

- repository: https://github.com/Mcompetitions/M4-methods/tree/6c1067e5a57161249b17289a565178dc7a3fb3ca (Repository of the M4 competition: Dataset/Train/Weekly-train.csv and Dataset/Test/Weekly-test.csv (359 weekly series, 13 test values each), 'Benchmarks and Evaluation.R' (the organisers' sMAPE, MASE, OWA and Naive2 code), 'Evaluation and Ranks.xlsx' (scores of all methods per frequency) and 'Point Forecasts' (the forecasts of every submission and benchmark).)
- benchmark: https://github.com/Mcompetitions/M4-methods/blob/6c1067e5a57161249b17289a565178dc7a3fb3ca/Evaluation%20and%20Ranks.xlsx (Sheet 'Point Forecasts-Frequency', column Weekly: sMAPE, MASE and OWA of the 49 submissions and the benchmarks; Naive2 9.161 and 2.777; lowest OWA 0.739 (submission 235: sMAPE 6.582, MASE 2.107); the competition's overall winner (submission 118) has 7.817, 2.356 and OWA 0.851 on the weekly series. Sheet 'Methods': submission 235 is Darin, S. and Stellwagen, E., Business Forecast Systems (Forecast Pro).)
- paper: https://doi.org/10.1016/j.ijforecast.2019.04.014 (Makridakis, Spiliotis and Assimakopoulos (2020), The M4 Competition: 100,000 time series and 61 forecasting methods, Int. J. Forecast. 36, 54-74: the competition's design and results (title, authors and pages checked at Crossref; the paper itself was not read for this task, and all numbers used here come from the repository files).)

## Limitations

- Only the 359 weekly series of the 100,000 M4 series are scored, with the competition's OWA restricted to them; the competition ranked methods by the OWA over all series. The reference is therefore the best weekly OWA of any entry, not the score of the overall winner.
- The competition's workbook prints sMAPE and MASE with three decimals and computes OWA from the rounded values (0.738606 for the best weekly entry); this evaluator uses unrounded values, under which the same forecasts score 0.738533. The reference is the latter.
- The scorer implements Naive2 and the MASE scale for frequency 1 only, the frequency the competition assigns to weekly data (no seasonal adjustment); it does not cover the other M4 frequencies.
- The test values are public (competition repository), so a candidate can reproduce them by embedding them, and every evaluation returns the error on the whole test set, so a search that reads its scores can fit it. The competition was blind.
- The seed (repeat the last observation) scores exactly 1.
- The candidate's scoring call runs in a child process that hides the data directory and the repository (defence in depth for honest program search, not a security boundary); the evaluator never imports the candidate, so its module-level code runs only in that child process.
