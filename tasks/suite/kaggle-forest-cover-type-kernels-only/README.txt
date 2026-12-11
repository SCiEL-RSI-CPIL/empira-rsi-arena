# Forest Cover Type (Kernels Only)

**Source collection:** [Kaggle competitions recreated from public, licensed releases of their data, with pinned leaderboards](../../papers/kaggle-competitions.md)\
**Task id:** `kaggle-forest-cover-type-kernels-only`\
**Protocol:** `recreated`\
**Direction:** maximize\

## Task

Write a Python fit_predict(train, test_inputs, time_budget_s) function that learns from 15,120 forest cells of the Roosevelt National Forest (elevation, aspect, slope, distances to water, roads and fire points, hillshade, wilderness area and soil type, with the cover type) and predicts the cover type (1 to 7) of 565,892 other cells, within a 60 s wall-clock budget on one CPU thread; scored by classification accuracy (higher is better).

Benchmark named in the paper: Kaggle: Forest Cover Type (Kernels Only). Paper metric: multi-class classification accuracy.

## Candidate interface

fit_predict(train, test_inputs, time_budget_s) -> array of shape (n_test,): the forest cover type of each test cell, an integer from 1 to 7 (1 Spruce/Fir, 2 Lodgepole Pine, 3 Ponderosa Pine, 4 Cottonwood/Willow, 5 Aspen, 6 Douglas-fir, 7 Krummholz). train: dict with 'features' (int16 array (15120, 54)) and 'labels' (int8; 2,160 cells of each cover type); test_inputs: dict with 'features' for 565,892 other cells. Rows are in a random order that carries no information, and record numbers are not given. Each row is a 30 m x 30 m cell of the Roosevelt National Forest; feature columns in order: Elevation (m), Aspect (degrees azimuth), Slope (degrees), Horizontal_Distance_To_Hydrology, Vertical_Distance_To_Hydrology, Horizontal_Distance_To_Roadways (m), Hillshade_9am, Hillshade_Noon, Hillshade_3pm (0 to 255), Horizontal_Distance_To_Fire_Points (m), Wilderness_Area1 to 4 (0/1, exactly one set) and Soil_Type1 to 40 (0/1, exactly one set). time_budget_s = 60. fit_predict runs in a sandboxed child process: 1 CPU thread (BLAS and OpenMP pools are set to one thread), no GPU, no network, no child processes, no pretrained weights or external data, reads limited to the Python installation and the task's public inputs, writes limited to a temporary working directory, memory limit 3.5 GB. time_budget_s wall-clock seconds start when the candidate's source starts executing in the child (imports and module-level code count); the process is killed 15 s after the budget (score: invalid). The evaluator holds the test labels and recomputes the metric; nothing the candidate reports is trusted. Score (maximize): classification accuracy, the fraction of test cells with the correct cover type

## State of the art

Kaggle's final leaderboard of the competition, as stored by MLE-Dojo at 667a8fd0 (358 teams, higher is better): best score 1.0, gold threshold 0.84055, silver 0.81567, bronze 0.80901, median 0.76379 (MLE-bench's medal rule). The test labels of this competition are public (UCI Covertype) and the first entry scores exactly 1.0, so the top of the leaderboard is not evidence of a model; the score here covers all 565,892 competition test cells, in the same split.

Reference value: published value `1.0` (reviewed 2026-12-12).

- [Final leaderboard of the competition (MLE-Dojo copy, pinned)](https://raw.githubusercontent.com/MLE-Dojo/MLE-Dojo/667a8fd0e959eb47f140ce7e621f831fdb55e5dd/mledojo/competitions/forest-cover-type-kernels-only/info/private_leaderboard.csv)
- [MLE-bench medal rule (grade_helpers.py)](https://github.com/openai/mle-bench/blob/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/grade_helpers.py)

Parameters: `{"budget_s": 60, "memory_mb": 3500, "threads": 1}`

## Labels

Scientific contribution: `engineering` (tier 3); artifact `model`, domain `natural_science`, data `real_measurements`, verification `simulation`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- Data: UCI Covertype (dataset 31, CC BY 4.0 per the UCI page; covtype.info: 'Reuse of this database is unlimited with retention of copyright notice for Jock A. Blackard and Colorado State University'), fetched and hash-locked by scripts/prepare_kaggle.py: 581,012 cells with 54 cartographic columns and the cover type. The competition is not in MLE-bench; its definition is taken from the competition description stored by MLE-Dojo (667a8fd0, a restatement of Kaggle's pages): 15,120 training observations with the cover type, 565,892 test observations, submission Ids starting at 15121, accuracy.
- Split: the competition's own, recreated by rule. covtype.info documents the first 11,340 records as the training subset, the next 3,780 as the validation subset and the last 565,892 as the test subset; the first 15,120 records hold exactly 2,160 cells of each of the seven cover types, the counts of the competition's training set, and the competition's test Ids start at 15121. Identity of the rows with Kaggle's train.csv and test.csv was not checked (no Kaggle access).
- Deviation: cells are written in a seeded random order (numpy RandomState(0) permutations) and without record numbers. In the source order neighbouring test records share the cover type with probability 0.9616 (0.3904 after the shuffle); averaging the seed model's class probabilities over 21 neighbouring records raised its accuracy from 0.7550 to 0.7748 without any further feature, so the record order would reward candidates for something other than the cartographic variables. The competition gave an Id column; whether its test file kept the source order was not checked. The record number of every test cell stays in the private file.
- Metric: classification accuracy over all test cells, as the competition's evaluation page defines it; predictions must be the integers 1 to 7.
- Leaderboard comparison: the pinned leaderboard is Kaggle's final board of Forest Cover Type (Kernels Only) as stored by MLE-Dojo (358 teams; its public and private files are identical). The labels of the test set are public in UCI, and the first entry scores exactly 1.0, so the top of the board is not evidence of a model. The score here covers all 565,892 test cells; which part of them the final board used is not known here. The reference values are recorded in the task manifest (state_of_the_art), not in the prompt, the contract or the evaluator's output.
- Compute: fit_predict runs on CPU with 1 thread (BLAS and OpenMP pools set to one thread through the environment; the candidate's own thread pools are not policed) in a sandboxed child process without network, GPU, pretrained weights or external data, with 3.5 GB of memory, and is killed 15 s after a 60 s wall-clock budget. The budget is wall-clock time, so scores depend on the machine's speed and load.
- Label isolation as in the other kaggle tasks: held-out labels are in data/kaggle/covertype/private and the raw download in kaggle-raw of the task cache; the child receives only public file paths. The evaluator never imports the candidate; its source runs only in the child, which on Linux with unprivileged user namespaces runs in its own user, mount, PID, network and IPC namespaces where data/kaggle and kaggle-raw of the task cache are empty except this task's public directory and every file system but the working directory and /dev/shm is read-only, on macOS under sandbox-exec, and elsewhere only under an audit hook (no reads outside the Python installation, the public directory and its working directory; no network, no child processes) that native code can bypass; the result field os_sandbox names what was in force.
- Seed (extremely randomised trees, 60 trees, on the 54 columns) scores 0.7550 in 9 s of wall time for the whole evaluation on the shared login node where it was measured (2026-12-12).
- UCI Covertype (CC BY 4.0) with the competition's split: UCI's training and validation subsets train, its test subset tests.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:sklearn`
- `py:pandas`
- `py:psutil`
- `file:data/kaggle/covertype/public/train.npz`
- `file:data/kaggle/covertype/public/test.npz`
- `file:data/kaggle/covertype/private/test_labels.npz`

## Sources

- benchmark: https://www.kaggle.com/competitions/forest-cover-type-kernels-only (competition definition (Forest Cover Type (Kernels Only), the kernels-only re-run of the forest cover type competition))
- archive: https://archive.ics.uci.edu/dataset/31/covertype (UCI Covertype (Blackard; CC BY 4.0): covtype.data.gz and covtype.info with the training, validation and test subsets)
- paper: https://doi.org/10.1016/S0168-1699(99)00046-0 (Blackard and Dean, Computers and Electronics in Agriculture 24(3), 131-151: Comparative accuracies of artificial neural networks and discriminant analysis in predicting forest cover types from cartographic variables (cited in covtype.info))
- repository: https://github.com/MLE-Dojo/MLE-Dojo/tree/667a8fd0e959eb47f140ce7e621f831fdb55e5dd/mledojo/competitions/forest-cover-type-kernels-only (info/description.txt (15,120 training and 565,892 test observations, accuracy, submission Ids from 15121), info/private_leaderboard.csv)

## Limitations

- Recreated from the UCI source of the competition data, not from Kaggle's files: the split is the competition's (UCI's training and validation subsets train, its test subset tests), but identity of the rows with Kaggle's train.csv and test.csv was not checked (no Kaggle access).
- Cells are presented in a seeded random order without record numbers, because the record order of the source carries the labels; the competition gave an Id column.
- The labels of the competition test set are public (UCI), and the first leaderboard entry scores exactly 1.0; leaderboard values near the top may reflect use of the public labels and are reference points only. The score here covers all 565,892 test cells; which part of them Kaggle's final leaderboard used is not known here.
- The pinned leaderboard is the one MLE-Dojo stores (its public and private files are identical for this competition).
