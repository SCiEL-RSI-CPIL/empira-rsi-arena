# LMSYS Chatbot Arena human preference predictions

**Source collection:** [Kaggle competitions recreated from public, licensed releases of their data, with pinned leaderboards](../../papers/kaggle-competitions.md)\
**Task id:** `kaggle-lmsys-chatbot-arena`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Write a Python fit_predict(train, test_inputs, time_budget_s) function that learns from 51,729 Chatbot Arena battles (a prompt, the responses of two language models and which response the user preferred) and predicts, for 5,748 other battles, the probabilities that the user preferred response A, preferred response B or declared a tie, within a 60 s wall-clock budget on one CPU thread; scored by the multi-class log loss (lower is better).

Benchmark named in the paper: Kaggle: LMSYS - Chatbot Arena Human Preference Predictions. Paper metric: multi-class log loss.

## Candidate interface

fit_predict(train, test_inputs, time_budget_s) -> float array of shape (n_test, 3): for each test battle the probabilities that the user preferred model A, preferred model B, or declared a tie (values in [0, 1], each row summing to 1). train: pandas.DataFrame with columns id (int), model_a and model_b (model names), prompt, response_a and response_b (str: JSON-encoded lists with one string, or null, per conversation turn) and the 0/1 columns winner_model_a, winner_model_b, winner_tie (51,729 Chatbot Arena battles); test_inputs: id, prompt, response_a, response_b for 5,748 other battles (model names are not given). time_budget_s = 60. fit_predict runs in a sandboxed child process: 1 CPU thread (BLAS and OpenMP pools are set to one thread), no GPU, no network, no child processes, no pretrained weights or external data, reads limited to the Python installation and the task's public inputs, writes limited to a temporary working directory, memory limit 3.5 GB. time_budget_s wall-clock seconds start when the candidate's source starts executing in the child (imports and module-level code count); the process is killed 15 s after the budget (score: invalid). The evaluator holds the test labels and recomputes the metric; nothing the candidate reports is trusted. Score (minimize): multi-class log loss (MLE-bench grade.py, scikit-learn's log_loss)

## State of the art

Kaggle's final leaderboard of the competition, as stored by MLE-bench at 507f92e1 (1,688 teams, lower is better): best score 0.96898, gold threshold 0.98392, silver 0.99277, bronze 1.00283, median 1.05212 (MLE-bench's medal rule). The leaderboard was computed on the competition's hidden test battles; this task scores 5,748 held-out training battles (MLE-bench's split, reproduced byte for byte), under a 60 s single-thread budget without pretrained models.

Reference value: published value `0.96898` (reviewed 2026-12-12).

- [Final leaderboard of the competition (MLE-bench copy, pinned)](https://media.githubusercontent.com/media/openai/mle-bench/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/competitions/lmsys-chatbot-arena/leaderboard.csv)
- [MLE-bench medal rule (grade_helpers.py)](https://github.com/openai/mle-bench/blob/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/grade_helpers.py)

Parameters: `{"budget_s": 60, "memory_mb": 3500, "threads": 1}`

## Labels

Scientific contribution: `engineering` (tier 3); artifact `model`, domain `machine_learning`, data `public_benchmark`, verification `simulation`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- Data: train.csv of the Hugging Face dataset lmarena-ai/arena-human-preference-55k (revision 18c29834, Apache-2.0 per the dataset card, published by the competition host; formerly lmsys/lmsys-arena-human-preference-55k), fetched and hash-locked by scripts/prepare_kaggle.py: 57,477 battles with id, model_a, model_b, prompt, response_a, response_b and the three 0/1 outcome columns.
- Verified identical to the data MLE-bench uses: MLE-bench's prepare.py (openai/mle-bench 507f92e1; train_test_split(test_size=0.1, random_state=0) on the training file) replayed on this file reproduces the MD5 checksums MLE-bench records for all four files it prepares from Kaggle's download (public train.csv, test.csv, sample_submission.csv; private answers.csv). The derivation refuses to write files whose checksums differ. The public train.csv (51,729 battles) and test.csv (5,748 battles: id, prompt, response_a, response_b) are those files byte for byte.
- Metric exactly as MLE-bench's grade.py: scikit-learn's multi-class log loss of the three probabilities against the one-hot outcome; values outside [0, 1] or rows that do not sum to 1 (to 6 decimals) are invalid. On the seed's predictions grade.py (executed from the pinned tree, submission rows shuffled) returns exactly the evaluator's value.
- Leaderboard comparison: Kaggle's leaderboard was computed on the competition's hidden test battles, which are not public; the test set here is MLE-bench's tenth of the training file, so medal thresholds are reference points for the same distribution, not scores on the same rows. The reference values are recorded in the task manifest (state_of_the_art), not in the prompt, the contract or the evaluator's output.
- Compute: fit_predict runs on CPU with 1 thread (BLAS and OpenMP pools set to one thread through the environment; the candidate's own thread pools are not policed) in a sandboxed child process without network, GPU, pretrained weights or external data, with 3.5 GB of memory, and is killed 15 s after a 60 s wall-clock budget. The budget is wall-clock time, so scores depend on the machine's speed and load. Leaderboard entries fine-tuned large pretrained language models on GPUs; here no pretrained model, tokenizer or embedding is available.
- Label isolation as in the other kaggle tasks: held-out labels are in data/kaggle/lmsys/private and the raw download in kaggle-raw of the task cache; the child receives only public file paths. The evaluator never imports the candidate; its source runs only in the child, which on Linux with unprivileged user namespaces runs in its own user, mount, PID, network and IPC namespaces where data/kaggle and kaggle-raw of the task cache are empty except this task's public directory and every file system but the working directory and /dev/shm is read-only, on macOS under sandbox-exec, and elsewhere only under an audit hook (no reads outside the Python installation, the public directory and its working directory; no network, no child processes) that native code can bypass; the result field os_sandbox names what was in force.
- Seed (multinomial logistic regression on the lengths of the two responses and of the prompt) scores 1.0601 in 7 s of wall time for the whole evaluation on the shared login node where it was measured (2026-12-12).
- The competition training file published by LMSYS (Apache-2.0), split 90/10 exactly as MLE-bench's prepare.py does.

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
- `file:data/kaggle/lmsys/public/train.csv`
- `file:data/kaggle/lmsys/public/test.csv`
- `file:data/kaggle/lmsys/private/test_labels.csv`

## Sources

- benchmark: https://www.kaggle.com/competitions/lmsys-chatbot-arena (competition definition (LMSYS - Chatbot Arena Human Preference Predictions))
- archive: https://huggingface.co/datasets/lmarena-ai/arena-human-preference-55k/tree/18c298340948c0e7f7727399fd459cca6ce0ca6f (train.csv, the competition training file published by LMSYS (Apache-2.0 per the dataset card))
- paper: https://arxiv.org/abs/2403.04132 (Chiang et al. 2024, Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference (cited by the dataset card))
- repository: https://github.com/openai/mle-bench/tree/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/competitions/lmsys-chatbot-arena (prepare.py (90/10 split, random_state 0), grade.py (multi-class log loss), checksums.yaml, leaderboard.csv)

## Limitations

- The test set is MLE-bench's: 10% of the competition's training file. Kaggle's leaderboard was computed on the competition's hidden test battles, so leaderboard values and medal thresholds are reference points for this split.
- The strongest leaderboard entries fine-tuned large pretrained language models on GPUs; here models are built from the training battles alone in 60 s on one CPU thread, so the thresholds are reference points rather than attainable targets.
- Prompts and responses are user and model text from a public chat service and can contain offensive content.
