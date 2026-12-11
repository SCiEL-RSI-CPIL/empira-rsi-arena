# Reversed-phase retention times of small molecules (METLIN SMRT subsample)

**Source collection:** [Physical chemistry and catalysis from the primary literature: source-based research tasks](../../papers/science-physical_chemistry.md)\
**Task id:** `science-physchem-smrt-retention-time`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Predict the liquid-chromatography retention time of small molecules on a reversed-phase column from their structure, on a fixed 10,000-molecule subsample of the METLIN SMRT dataset (7,500 training and 2,500 test molecules). The evaluator scores the mean absolute error in seconds on the test molecules.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_inputs, train_targets, test_inputs, info) -> list of len(test_inputs) floats: predicted reversed-phase retention times (s). Inputs are standard InChI strings of small molecules from the METLIN SMRT dataset (Domingo-Almenara et al. 2019); train_targets are the measured retention times (s) of 7500 training molecules; 2500 test molecules are predicted in one call; info = {'task', 'property', 'unit', 'input', 'split', 'n_train', 'n_test'}. About 3 per cent of the molecules were not retained by the column and elute within the first minutes; they are kept in both sets. Returned predictions must be finite. Runs in a separate process that receives only these arguments (no held-out values), with one thread (OMP/MKL/OpenBLAS set to 1), at most 4 GB of memory, no network, no subprocesses and no read access to the repository or prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); the call must finish within 100 s of wall-clock time. Score: mean absolute error on the test molecules (s; minimize); the median absolute error and the MAE of retained molecules (measured retention time of at least 300 s) are reported

## State of the art

Value recorded: 57 s, the mean absolute error of the paper's deep-learning model on its validation set (median absolute error 35 s; mean and median relative errors 47.8 and 4.6 per cent; without the non-retained molecules 6.8 and 4.5 per cent), Domingo-Almenara et al. 2019, Results, 'Application of deep learning for RT prediction'. A random forest on fingerprints gave mean and median errors of 66 and 42 s (same section, Supplementary Fig. 2). Not protocol-identical: these models were trained on 75 per cent of all 80,038 molecules (eight times the training set of this task) and validated on a random 25 per cent that was not published. The values show what the full dataset supports; a score near them on this subsample would be a strong result. Later work on the full dataset may report lower errors.

Reference value: published value `57.0` (reviewed 2026-12-12).

- [The METLIN small molecule dataset for machine learning-based retention time prediction](https://doi.org/10.1038/s41467-019-13680-7)

Parameters: `{"task": "smrt"}`

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `real_measurements`, verification `sampled`, reference `none`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Predict the retention time of a small molecule in reversed-phase liquid chromatography from its structure.

Why it matters: Retention time is an orthogonal piece of evidence to mass spectra; accurate predictions remove false candidates when metabolites and other small molecules are identified in untargeted mass spectrometry.

- [The METLIN small molecule dataset for machine learning-based retention time prediction](https://doi.org/10.1038/s41467-019-13680-7): Main research objective: Provide experimental retention times of 80,038 molecules and show that a model trained on them predicts retention times well enough to help annotate small molecules. Task connection: The task uses a fixed subsample of its dataset and its error measures.

The cited papers' main objective is the underlying problem the task scores; the local data, splits and limits are stated in the task's limitations.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- The source defines no split and trains on 60,028 molecules. This task uses a fixed 10,000-molecule subsample so that one evaluation fits the time limit: molecules ordered by the SHA-256 of their PubChem identifier, the first 7,500 training and the next 2,500 test (the paper's 75/25 ratio). Published errors refer to the full dataset and an unpublished random split; they are compared, not reproduced.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `py:sklearn`
- `file:data/physical_chemistry/smrt/retention_time_subsample.json`

## Sources

- paper: https://doi.org/10.1038/s41467-019-13680-7 (Domingo-Almenara et al., Nat. Commun. 10, 5811 (2019): the SMRT dataset of 80,038 molecules, deep-learning model on a random 75/25 split (Results, 'Application of deep learning for RT prediction', Fig. 1), non-retained molecules, random-forest comparison (Supplementary Fig. 2).)
- archive: https://doi.org/10.6084/m9.figshare.8038913.v1 (The METLIN small molecule dataset for machine learning-based retention time prediction, version 1: SMRT_dataset.csv (PubChem identifier, retention time in seconds, InChI); Apache 2.0, acknowledgment of the source required.)

## Limitations

- A 10,000-molecule subsample chosen by a hash of the PubChem identifier, so that one evaluation fits the time limit; the paper trains on 60,028 molecules, and its errors are therefore not reproduced or directly comparable.
- The source publishes no split; the paper's validation molecules were drawn at random and are unknown.
- One chromatographic method (one column, gradient and instrument); retention times do not transfer to other methods without a projection.
- About 3 per cent of the molecules are not retained and elute within the first minutes; they dominate the mean error, as the paper notes. The mean absolute error over all test molecules is scored; the retained-only error is reported.
- Thirteen of the 10,000 InChI strings are not parsed by the RDKit version used here; candidates must handle such inputs.
- The held-out values are public in the source deposit; candidates or settings tuned on them overfit, so treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
