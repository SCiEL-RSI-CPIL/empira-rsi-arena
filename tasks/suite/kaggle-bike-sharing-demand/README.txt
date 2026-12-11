# Bike Sharing Demand

**Source collection:** [Kaggle competitions recreated from public, licensed releases of their data, with pinned leaderboards](../../papers/kaggle-competitions.md)\
**Task id:** `kaggle-bike-sharing-demand`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Write a Python fit_predict(train, test_inputs, time_budget_s) function that learns from the hourly bike rental counts of the first 19 days of every month of 2011 and 2012 in Washington, D.C. (with calendar and weather columns) and predicts the rental count of every hour from the 20th to the end of each month, within a 60 s wall-clock budget on one CPU thread; scored by the root mean squared logarithmic error (lower is better).

Benchmark named in the paper: Kaggle: Bike Sharing Demand. Paper metric: root mean squared logarithmic error.

## Candidate interface

fit_predict(train, test_inputs, time_budget_s) -> float array of shape (n_test,): the predicted number of bike rentals (non-negative) in each test hour, in the order of test_inputs. train: pandas.DataFrame with one row per recorded hour of the first 19 days of every month of 2011 and 2012 (10,886 rows): datetime (str, 'YYYY-MM-DD HH:MM:SS'), season (1 to 4), holiday (0/1), workingday (0/1), weather (1 clear or few clouds, 2 mist or cloudy, 3 light rain or snow, 4 heavy rain or snow), temp and atemp (temperature and felt temperature in Celsius), humidity (per cent), windspeed, casual, registered and count (= casual + registered rentals started in the hour); test_inputs: the columns datetime to windspeed for the hours from the 20th to the end of each month (6,493 rows). time_budget_s = 60. fit_predict runs in a sandboxed child process: 1 CPU thread (BLAS and OpenMP pools are set to one thread), no GPU, no network, no child processes, no pretrained weights or external data, reads limited to the Python installation and the task's public inputs, writes limited to a temporary working directory, memory limit 3.5 GB. time_budget_s wall-clock seconds start when the candidate's source starts executing in the child (imports and module-level code count); the process is killed 15 s after the budget (score: invalid). The evaluator holds the test labels and recomputes the metric; nothing the candidate reports is trusted. Score (minimize): root mean squared logarithmic error, sqrt(mean((log(p + 1) - log(a + 1))^2)) over the test hours for predicted counts p and actual counts a

## State of the art

Kaggle's final leaderboard of the competition, as stored by MLE-Dojo at 667a8fd0 (3,242 teams, lower is better): best score 0.33756, gold threshold 0.36367, silver 0.3901, bronze 0.40856, median 0.49644 (MLE-bench's medal rule). The score here covers all 6,493 competition test hours, in the competition's own split; the test labels are public (UCI Bike Sharing), so leaderboard entries may have used them, and the leaderboard had no compute limit.

Reference value: published value `0.33756` (reviewed 2026-12-12).

- [Final leaderboard of the competition (MLE-Dojo copy, pinned)](https://raw.githubusercontent.com/MLE-Dojo/MLE-Dojo/667a8fd0e959eb47f140ce7e621f831fdb55e5dd/mledojo/competitions/bike-sharing-demand/info/private_leaderboard.csv)
- [MLE-bench medal rule (grade_helpers.py)](https://github.com/openai/mle-bench/blob/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/grade_helpers.py)

Parameters: `{"budget_s": 60, "memory_mb": 3500, "threads": 1}`

## Labels

Scientific contribution: `engineering` (tier 3); artifact `model`, domain `machine_learning`, data `real_measurements`, verification `simulation`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- Data: UCI Bike Sharing (dataset 275, CC BY 4.0 per the UCI page), hour.csv with the 17,379 recorded hours of 2011 and 2012, fetched and hash-locked by scripts/prepare_kaggle.py. The competition names this dataset and the UCI repository as its source (description stored by MLE-Dojo at 667a8fd0); the competition is not in MLE-bench.
- Split: the competition's own rule, 'the training set is comprised of the first 19 days of each month, while the test set is the 20th to the end of the month': 10,886 training hours and 6,493 test hours. Columns and units follow the competition's data fields: datetime, season, holiday, workingday, weather (UCI weathersit), temp, atemp, humidity and windspeed restored from UCI's normalised columns with the factors of its Readme (x 41, x 50, x 100, x 67), casual, registered and count (training only). Consistency with the competition: the first test hour is 2011-01-20 00:00:00, the first row of the competition's submission format. Identity of the rows with Kaggle's train.csv and test.csv was not checked (no Kaggle access).
- Metric: root mean squared logarithmic error over the test hours, sqrt(mean((log(p + 1) - log(a + 1))^2)), as the competition's evaluation page defines it; negative predictions are invalid. The value equals scikit-learn's root_mean_squared_log_error (tests/test_kaggle_tables.py).
- The competition asked for predictions that use only information available before the rental period; like Kaggle's leaderboard, the evaluator does not enforce this, and the training hours of later months are available to the candidate.
- Leaderboard comparison: the pinned leaderboard is Kaggle's final board as stored by MLE-Dojo (3,242 teams; its public and private files are identical). The score here covers all 6,493 test hours; which part of them the final board used is not known here. The test labels are public in UCI, so leaderboard entries may have used them (not examined). The reference values are recorded in the task manifest (state_of_the_art), not in the prompt, the contract or the evaluator's output.
- Compute: fit_predict runs on CPU with 1 thread (BLAS and OpenMP pools set to one thread through the environment; the candidate's own thread pools are not policed) in a sandboxed child process without network, GPU, pretrained weights or external data, with 3.5 GB of memory, and is killed 15 s after a 60 s wall-clock budget. The budget is wall-clock time, so scores depend on the machine's speed and load.
- Label isolation as in the other kaggle tasks: held-out labels are in data/kaggle/bike/private and the raw download in kaggle-raw of the task cache; the child receives only public file paths. The evaluator never imports the candidate; its source runs only in the child, which on Linux with unprivileged user namespaces runs in its own user, mount, PID, network and IPC namespaces where data/kaggle and kaggle-raw of the task cache are empty except this task's public directory and every file system but the working directory and /dev/shm is read-only, on macOS under sandbox-exec, and elsewhere only under an audit hook (no reads outside the Python installation, the public directory and its working directory; no network, no child processes) that native code can bypass; the result field os_sandbox names what was in force.
- Seed (gradient-boosted trees on calendar and weather columns, fitted to log(count + 1)) scores 0.4369 in 3 s of wall time for the whole evaluation on the shared login node where it was measured (2026-12-12).
- UCI Bike Sharing hour.csv (CC BY 4.0) in the competition's units and columns, split by day of month as the competition defines.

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
- `file:data/kaggle/bike/public/train.csv`
- `file:data/kaggle/bike/public/test.csv`
- `file:data/kaggle/bike/private/test_labels.csv`

## Sources

- benchmark: https://www.kaggle.com/competitions/bike-sharing-demand (competition definition (Bike Sharing Demand))
- archive: https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset (UCI Bike Sharing (Fanaee-T; CC BY 4.0): hour.csv and Readme.txt with the normalisation of the weather columns)
- paper: https://doi.org/10.1007/s13748-013-0040-3 (Fanaee-T and Gama 2013, Progress in Artificial Intelligence: Event labeling combining ensemble detectors and background knowledge (the citation the competition and the dataset ask for))
- repository: https://github.com/MLE-Dojo/MLE-Dojo/tree/667a8fd0e959eb47f140ce7e621f831fdb55e5dd/mledojo/competitions/bike-sharing-demand (info/description.txt (training set: first 19 days of each month; test set: 20th to end of month; RMSLE; data fields), info/private_leaderboard.csv)

## Limitations

- Recreated from the UCI source of the competition data, not from Kaggle's files: the split rule and the columns are the competition's, but identity of the rows with Kaggle's train.csv and test.csv was not checked (no Kaggle access).
- The competition asked participants to use only information available before each rental period; neither Kaggle's leaderboard nor this evaluator enforces that.
- The labels of the competition test set are public (UCI); the leaderboard may contain entries that used them, which was not examined. The score here covers all 6,493 test hours; which part of them Kaggle's final leaderboard used is not known here.
- The pinned leaderboard is the one MLE-Dojo stores (its public and private files are identical for this competition).
