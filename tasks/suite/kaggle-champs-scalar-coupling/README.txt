# Predicting Molecular Properties (CHAMPS scalar coupling)

**Source collection:** [Kaggle competitions recreated from public, licensed releases of their data, with pinned leaderboards](../../papers/kaggle-competitions.md)\
**Task id:** `kaggle-champs-scalar-coupling`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Write a Python fit_predict(train, test_inputs, time_budget_s) function that learns from the NMR scalar coupling constants of 76,502 small organic molecules (atom pairs with their coupling type and the molecule's 3-D geometry) and predicts the coupling constant of every listed atom pair in 8,501 other molecules, within a 60 s wall-clock budget on one CPU thread; scored by the mean over the eight coupling types of the logarithm of the mean absolute error (lower is better).

Benchmark named in the paper: Kaggle: Predicting Molecular Properties. Paper metric: mean over coupling types of log(mean absolute error).

## Candidate interface

fit_predict(train, test_inputs, time_budget_s) -> float array of shape (n_test,): the scalar coupling constant (Hz) of every test atom pair, in the order of test_inputs. train: dict of numpy arrays for 76,502 molecules of H, C, N, O and F with 4,194,325 couplings. Per coupling: id (int64), molecule (int32 index of its molecule), atom_index_0 and atom_index_1 (int16, the two coupled atoms; atom_index_0 is always a hydrogen), type (int8 code into ['1JHC', '1JHN', '2JHC', '2JHH', '2JHN', '3JHC', '3JHH', '3JHN']: the number of bonds between the two atoms and the element of the second atom) and scalar_coupling_constant (float64). Per molecule: molecule_name and molecule_atom_start (int64, length n_molecules + 1); atom i of molecule m is row molecule_atom_start[m] + i of the atom arrays. Per atom: atom_element (int8 atomic number: 1, 6, 7, 8 or 9) and atom_xyz (float64 (n_atoms, 3), Cartesian coordinates in Angstrom). test_inputs: the same arrays for 8,501 other molecules (463,822 couplings) without scalar_coupling_constant. time_budget_s = 60. fit_predict runs in a sandboxed child process: 1 CPU thread (BLAS and OpenMP pools are set to one thread), no GPU, no network, no child processes, no pretrained weights or external data, reads limited to the Python installation and the task's public inputs, writes limited to a temporary working directory, memory limit 3.5 GB. time_budget_s wall-clock seconds start when the candidate's source starts executing in the child (imports and module-level code count); the process is killed 15 s after the budget (score: invalid). The evaluator holds the test labels and recomputes the metric; nothing the candidate reports is trusted. Score (minimize): mean over the eight coupling types of the natural logarithm of the mean absolute error within the type (MLE-bench grade.py; a type predicted with zero error has no logarithm and makes the candidate invalid)

## State of the art

Kaggle's final leaderboard of the competition, as stored by MLE-bench at 507f92e1 (2,739 teams, lower is better): best score -3.23968, gold threshold -2.87509, silver -2.03119, bronze -1.90122, median -0.9529 (MLE-bench's medal rule). The leaderboard was computed on the competition's hidden test molecules; this task scores 8,501 held-out training molecules (MLE-bench's convention), under a 60 s single-thread budget that leaderboard entries did not have.

Reference value: published value `-3.23968` (reviewed 2026-12-12).

- [Final leaderboard of the competition (MLE-bench copy, pinned)](https://media.githubusercontent.com/media/openai/mle-bench/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/competitions/champs-scalar-coupling/leaderboard.csv)
- [MLE-bench medal rule (grade_helpers.py)](https://github.com/openai/mle-bench/blob/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/grade_helpers.py)

Parameters: `{"budget_s": 60, "memory_mb": 3500, "threads": 1}`

## Labels

Scientific contribution: `engineering` (tier 3); artifact `model`, domain `natural_science`, data `public_benchmark`, verification `simulation`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- Data: the organisers' release of the competition dataset, kaggle_dataset.tar.gz (version 1) of the OSF project kcaht, fetched and hash-locked by scripts/prepare_kaggle.py (435,943,453 bytes; the SHA-256 equals the one OSF records). The project is named in the data availability statement of Bratholm et al. 2021 (PLoS ONE 16(7): e0253612) and its licence is stated in the organisers' repository larsbratholm/champs_kaggle (fda4f213, dataset_generation/data/LICENCE): 'The dataset is derivative works of QM9 and is shared under CC BY-NC-SA 4.0'. The evaluator uses data_train.csv (4,658,147 couplings of 85,003 molecules, ids 0 to 4,658,146) and structures.csv. Checked: the molecules of data_train.csv are exactly the 85,003 names of the repository's training_molecules.txt; the release's data_test.csv is byte-identical to analysis/data/data_test.csv.gz, the table the organisers scored the teams' submissions against. The repository's README says the release differs slightly from the competition files in the supplementary tables of a small number of molecules (a symmetry error); Kaggle's own files were not compared (no Kaggle access).
- Split replayed from MLE-bench's prepare.py (openai/mle-bench 507f92e1): the training molecules, grouped by name in sorted order, are split 90/10 with scikit-learn's train_test_split(test_size=0.1, random_state=0), giving 76,502 training molecules (4,194,325 couplings) and 8,501 test molecules (463,822 couplings), rows in the order prepare.py writes them. MLE-bench's own code, run literally on data_train.csv, yields the same test and training ids in the same order as the prepared files (validation/kaggle-checks.json). Not reproduced: the MD5 checksums MLE-bench records for its prepared answers.csv, test.csv, sample_submission.csv, train.csv and structures.csv (0 of 5; the sample submission holds only ids, so the id sequence of MLE-bench's prepared test set differs from the one its pinned prepare.py yields on this release). The cause is not resolved here: Kaggle's train.csv may differ from the organisers' release in row ids, or the recorded checksums may come from other code. Identity of this test set with the one MLE-bench grades on is therefore not established.
- Deviations from MLE-bench's prepared data: (1) the geometry of the test molecules is handed over, as in the Kaggle competition (structures.csv covered training and test molecules); MLE-bench's prepare.py keeps structures.csv and the xyz files for its new training molecules only (it asserts that the filtered tables contain exactly the training molecules), which leaves its test couplings without geometry; (2) the training-only supplementary tables (dipole moments, magnetic shielding tensors, Mulliken charges, potential energies, scalar coupling contributions) are not provided.
- Metric exactly as MLE-bench's grade.py: for each of the eight coupling types the natural logarithm of the mean absolute error, averaged over the types. On the seed's predictions grade.py (executed from the pinned tree, submission rows shuffled) returns exactly the evaluator's value. A type predicted with zero error has no logarithm and makes the candidate invalid (the competition's metric floors the error at 1e-9 per its evaluation text; grade.py does not).
- Leaderboard comparison: Kaggle's leaderboard was computed on the competition's hidden test set (45,772 other molecules; the organisers' release contains them with their values, unused here). The test set here is a tenth of the training molecules, as in MLE-bench, so medal thresholds are reference points for the same distribution of molecules, not scores on the same rows. The reference values are recorded in the task manifest (state_of_the_art), not in the prompt, the contract or the evaluator's output.
- Compute: fit_predict runs on CPU with 1 thread (BLAS and OpenMP pools set to one thread through the environment; the candidate's own thread pools are not policed) in a sandboxed child process without network, GPU, pretrained weights or external data, with 3.5 GB of memory, and is killed 15 s after a 60 s wall-clock budget. The budget is wall-clock time, so scores depend on the machine's speed and load. Leaderboard entries trained graph networks and transformers on GPUs for hours to days.
- Label isolation as in the other kaggle tasks: held-out labels are in data/kaggle/champs/private and the raw download in kaggle-raw of the task cache; the child receives only public file paths. The evaluator never imports the candidate; its source runs only in the child, which on Linux with unprivileged user namespaces runs in its own user, mount, PID, network and IPC namespaces where data/kaggle and kaggle-raw of the task cache are empty except this task's public directory and every file system but the working directory and /dev/shm is read-only, on macOS under sandbox-exec, and elsewhere only under an audit hook (no reads outside the Python installation, the public directory and its working directory; no network, no child processes) that native code can bypass; the result field os_sandbox names what was in force.
- Seed (mean coupling constant per coupling type in 200 quantile bins of the distance between the two atoms) scores 0.7701 in 3 s of wall time for the whole evaluation on the shared login node where it was measured (2026-12-12).
- The organisers' release of the competition data (CC BY-NC-SA 4.0), split by molecule as in MLE-bench's prepare.py.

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
- `file:data/kaggle/champs/public/train.npz`
- `file:data/kaggle/champs/public/test.npz`
- `file:data/kaggle/champs/private/test_labels.npz`

## Sources

- benchmark: https://www.kaggle.com/c/champs-scalar-coupling (competition definition (Predicting Molecular Properties, hosted by CHAMPS))
- archive: https://osf.io/kcaht/ (organisers' release: kaggle_dataset.tar.gz (version 1) with data_train.csv and structures.csv)
- repository: https://github.com/larsbratholm/champs_kaggle/tree/fda4f213d02fd5e0138a86c52b4140c9f94fec6e (organisers' repository: dataset_generation/data/LICENCE (CC BY-NC-SA 4.0), list of training molecules, analysis of the submissions)
- paper: https://doi.org/10.1371/journal.pone.0253612 (Bratholm et al. 2021, A community-powered search of machine learning strategy space to find NMR property prediction models (data availability: osf.io/kcaht and the repository))
- repository: https://github.com/openai/mle-bench/tree/507f92e1138bb6e40dac5c6ee7a6758e6424bf97/mlebench/competitions/champs-scalar-coupling (prepare.py (90/10 split of the training molecules, random_state 0), grade.py (mean over types of log MAE), leaderboard.csv)

## Limitations

- The data licence is CC BY-NC-SA 4.0 (non-commercial, share-alike); this repository redistributes none of it.
- The test set is MLE-bench's: 10% of the competition's training molecules. Kaggle's leaderboard was computed on the competition's own hidden test molecules, so leaderboard values and medal thresholds are reference points for this split, not scores on the same molecules.
- MLE-bench's recorded MD5 checksums of its prepared files are not reproduced from the organisers' release, so identity of this test set with the one MLE-bench grades on is not established (see the notes).
- Leaderboard entries were trained on GPUs for hours to days; the 60 s single-thread budget makes the thresholds reference points rather than attainable targets.
