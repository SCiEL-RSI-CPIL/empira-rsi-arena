# Aqueous solubility from molecular structure (Delaney's ESOL set)

**Source collection:** [Chemistry from the primary literature: molecular property and reactivity prediction: source-based research tasks](../../papers/science-chemistry_literature.md)\
**Task id:** `science-chemlit-esol-aqueous-solubility`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Predict the measured aqueous solubility (log10 of mol/L) of organic compounds from their structure, on the 1128 compounds of Delaney's ESOL study with a fixed five-fold cross-validation. The evaluator scores the root-mean-square error of the out-of-fold predictions over all compounds.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_molecules, train_values, test_molecules, info) -> list of len(test_molecules) floats: predicted log10 aqueous solubilities in mol/L. The 1128 compounds of Delaney (2004) with their measured solubilities; molecule = {'smiles', 'name' (compound name)}. Called once for each of five fixed folds: a call gets the other four folds with their values as training data and the held-out fold without values; info = {'dataset', 'property', 'unit', 'metric', 'fold', 'n_folds', 'n_train', 'n_test'}. Rows that are the same molecule are in the same fold. Every call runs in a fresh child process that receives only these arguments (no held-out values), on one thread (OMP/MKL/OpenBLAS set to 1; CPU time is limited to the wall-clock limit plus 30 s), with at most 3 GB of memory, no network, no subprocesses and no read access to the repository or the prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); the five calls together must finish within 100 s of wall-clock time and one call within 40 s. Score: root-mean-square error in log10(mol/L) of the pooled out-of-fold predictions for all 1128 compounds (minimize); MAE, RMSE, R^2, correlations, the error of each fold and the error of the training-mean predictor are reported

## State of the art

Reference: the estimates of Delaney's ESOL equation, as distributed with the measurements, have an RMSE of 0.9101 log units against the measured solubilities of the same 1128 compounds, computed here with the task's metric from the pinned file (mean absolute error 0.6979, R^2 0.811). The article's own statistics could not be read and are not quoted. This is a simple published equation, not a best-known value. Published machine-learning errors on other splits: MoleculeNet (random 80/10/10 splits, test RMSE) 0.58 +/- 0.03 for a message-passing network, 0.99 +/- 0.14 for XGBoost and 1.07 +/- 0.19 for a random forest. Later work may report lower values.

Reference value: published value `0.9101` (reviewed 2026-12-12).

- [ESOL: Estimating Aqueous Solubility Directly from Molecular Structure](https://doi.org/10.1021/ci034243x)
- [MoleculeNet: a benchmark for molecular machine learning](https://arxiv.org/abs/1703.00564)

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `real_measurements`, verification `sampled`, reference `none`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Estimate the aqueous solubility of an organic compound directly from its molecular structure.

Why it matters: Aqueous solubility limits the absorption of drugs and the uptake and environmental fate of agrochemicals; a reliable estimate from structure alone lets chemists rank compounds before they are made.

- [ESOL: Estimating Aqueous Solubility Directly from Molecular Structure](https://doi.org/10.1021/ci034243x): Main research objective: Estimate aqueous solubility directly from molecular structure with a simple equation (the title's stated aim; the article text could not be read, see the task's limitations). Task connection: The task predicts the measured solubilities of the article's 1128 public compounds, and the article's estimates are its reference.

The cited article's objective is the property the task scores. The same property is the target of two other tasks of this library with other data; the overlap is stated in the task's limitations.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- The source defines no split; the five folds are fixed at preparation by ordering the groups that must stay together by a salted SHA-256 of their key and dealing them to the folds in turn (chemlit_sources.fold_assignment), and are part of the hash-locked prepared file. The ESOL equation's estimates stored in the same file are scored with this evaluator's metric on the same 1128 compounds as a reference; Delaney's article could not be read, so no value of the article is reproduced. Published machine-learning errors come from other splits.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `py:sklearn`
- `file:data/chemistry_literature/esol.json`

## Sources

- paper: https://doi.org/10.1021/ci034243x (Delaney, 'ESOL: Estimating Aqueous Solubility Directly from Molecular Structure', J. Chem. Inf. Comput. Sci. 44, 1000-1005 (2004). Title, journal and pages from the Crossref record; the article text could not be read (the publisher's site refused automated access on 2026-12-12).)
- repository: https://github.com/deepchem/deepchem/blob/455d07f3e17e880a4d980b5b0365e4a02b417e14/datasets/delaney-processed.csv (delaney-processed.csv at the pinned commit: 1128 compounds with measured log solubility, the ESOL estimate ('ESOL predicted log solubility in mols per litre') and SMILES; repository under the MIT licence.)
- paper: https://arxiv.org/abs/1703.00564 (Wu et al., MoleculeNet (Chem. Sci. 9, 513, 2018; arXiv 1703.00564): Table 8, ESOL test RMSE of eight models on random 80/10/10 splits.)

## Limitations

- Aqueous solubility is also the target of two other tasks of this library with other data (the Biogen ADME solubility task and, among the instance-level tasks, TDC's AqSolDB task, whose data collection includes Delaney's set). This task differs in the source study, the protocol and its reference, the published ESOL equation; it adds no new property.
- Delaney's article could not be read. The reference is the article's estimate of each compound as distributed in the public file, scored here; the article's own error statistics are not quoted, and it could not be checked whether these 1128 compounds were part of the set the equation was fitted to (if so, the reference is an in-sample fit of a few-parameter equation).
- The source defines no split. The five folds are fixed by this library (hash-ordered; the eleven molecules that occur twice in the file keep both rows in one fold), so published machine-learning errors, which come from other splits, are comparison values.
- The measured values are public; a candidate that embeds them, or settings tuned on these folds, overfits. Treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
- The fingerprint random-forest seed scores 0.921 log units in 29 s on one thread; the ESOL equation's estimates score 0.910 on the same compounds.
