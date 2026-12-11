# Hydration free energies of small molecules (FreeSolv)

**Source collection:** [Chemistry from the primary literature: molecular property and reactivity prediction: source-based research tasks](../../papers/science-chemistry_literature.md)\
**Task id:** `science-chemlit-freesolv-hydration-free-energy`\
**Protocol:** `recreated_verified`\
**Direction:** minimize\

## Task

Predict the experimental hydration free energy (kcal/mol) of small neutral molecules from their structure, on the 642 compounds of the FreeSolv database with a fixed five-fold cross-validation. The evaluator scores the root-mean-square error of the out-of-fold predictions over all compounds.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_molecules, train_values, test_molecules, info) -> list of len(test_molecules) floats: predicted hydration free energies in kcal/mol. The 642 neutral molecules of FreeSolv 0.52 (Mobley and Guthrie 2014) with their experimental hydration free energies; molecule = {'smiles', 'name' (IUPAC name)}. Called once for each of five fixed folds: a call gets the other four folds with their values as training data and the held-out fold without values; info = {'dataset', 'property', 'unit', 'metric', 'fold', 'n_folds', 'n_train', 'n_test'}. Every call runs in a fresh child process that receives only these arguments (no held-out values), on one thread (OMP/MKL/OpenBLAS set to 1; CPU time is limited to the wall-clock limit plus 30 s), with at most 3 GB of memory, no network, no subprocesses and no read access to the repository or the prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); the five calls together must finish within 100 s of wall-clock time and one call within 40 s. Score: root-mean-square error in kcal/mol of the pooled out-of-fold predictions for all 642 molecules (minimize); MAE, RMSE, R^2, correlations, the error of each fold and the error of the training-mean predictor are reported

## State of the art

Reference: the alchemical free-energy calculations published with the database (GAFF, AM1-BCC charges, TIP3P water) have an RMS error of 1.5416 kcal/mol against experiment on the same 642 molecules, computed here with the task's metric from the pinned file (mean absolute error 1.1135, mean signed error +0.3169). Duarte Ramos Matos et al. (2017) publish for these calculations an RMS error of 6.4 +/- 0.3 kJ/mol (1.53 kcal/mol), an average absolute error of 4.7 +/- 0.2 kJ/mol and an average error of 1.3 +/- 0.3 kJ/mol; the recomputed values are 6.45, 4.66 and 1.33 kJ/mol. This is a physical model without training data, not a best-known value. Published machine-learning errors on other splits: MoleculeNet (random 80/10/10 splits, test RMSE) 1.15 +/- 0.12 for a message-passing network, 1.74 +/- 0.15 for XGBoost and 2.03 +/- 0.22 for a random forest. Later work may report lower values.

Reference value: published value `1.5416` (reviewed 2026-12-12).

- [Approaches for calculating solvation free energies and enthalpies demonstrated with an update of the FreeSolv database](https://doi.org/10.1021/acs.jced.7b00104)
- [FreeSolv: a database of experimental and calculated hydration free energies, with input files](https://doi.org/10.1007/s10822-014-9747-x)
- [MoleculeNet: a benchmark for molecular machine learning](https://arxiv.org/abs/1703.00564)

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `real_measurements`, verification `sampled`, reference `published_value`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Predict the free energy of transferring a small molecule from the gas phase into water (its hydration free energy) from its structure.

Why it matters: Hydration free energies determine solubility, partitioning and the desolvation cost of binding; they are the standard test of solvation models and force fields used in drug discovery, and each one is costly to measure or to simulate.

- [Approaches for calculating solvation free energies and enthalpies demonstrated with an update of the FreeSolv database](https://doi.org/10.1021/acs.jced.7b00104): Main research objective: Explain how solvation free energies are calculated with alchemical simulations and recalculate the hydration free energies of all FreeSolv compounds to test a fixed-charge force field against experiment. Task connection: The task predicts the same experimental values for the same 642 compounds, and the article's calculated values are its reference.
- [FreeSolv: a database of experimental and calculated hydration free energies, with input files](https://doi.org/10.1007/s10822-014-9747-x): Main research objective: Curate experimental hydration free energies of small neutral molecules together with calculated values so that computational methods can be tested on them. Task connection: The task uses this database (version 0.52) unchanged.

The cited articles' main objective is computing hydration free energies and comparing them with experiment; the local split and the limits of the comparison are stated in the task's limitations.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- The source defines no split; the five folds are fixed at preparation by ordering the groups that must stay together by a salted SHA-256 of their key and dealing them to the folds in turn (chemlit_sources.fold_assignment), and are part of the hash-locked prepared file. Reference check (tests/test_science_chemistry_literature.py, validation/chemistry-literature-checks.json): the calculated hydration free energies stored in the same file, scored with this evaluator's metric on the same 642 molecules, give the RMS error, mean absolute error and mean signed error that Duarte Ramos Matos et al. (2017) publish for them. Published machine-learning errors come from other splits and are compared, not reproduced.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `py:sklearn`
- `file:data/chemistry_literature/freesolv.json`

## Sources

- paper: https://doi.org/10.1007/s10822-014-9747-x (Mobley and Guthrie, J. Comput.-Aided Mol. Des. 28, 711-720 (2014): the FreeSolv database of experimental and calculated hydration free energies; section 3 'Database contents' gives the error statistics of the calculated values of the first release (643 compounds). Read in the author manuscript PMC4113415.)
- paper: https://doi.org/10.1021/acs.jced.7b00104 (Duarte Ramos Matos, Kyu, Loeffler, Chodera, Shirts and Mobley, J. Chem. Eng. Data 62, 1559-1569 (2017): recalculation of the hydration free energies of all FreeSolv compounds; section 'FreeSolv hydration free energy results' gives the average error, RMS error and average absolute error of the calculated values. Read in the author manuscript PMC5648357.)
- repository: https://github.com/MobleyLab/FreeSolv/tree/6c7d19b4b565537365ffd22006aa2cd4643200c6 (database.txt, version 0.52 (first line of the file), at the pinned commit; data under CC BY 4.0 (LICENSE and README section 'License').)
- paper: https://arxiv.org/abs/1703.00564 (Wu et al., MoleculeNet (Chem. Sci. 9, 513, 2018; arXiv 1703.00564): Table 8, FreeSolv test RMSE of eight models on random 80/10/10 splits; text on the calculated values in the section on physical chemistry tasks.)

## Limitations

- The source defines no split. The five folds are fixed by this library (hash-ordered, one fold per molecule), so published machine-learning errors, which come from other splits, are comparison values and not results of this protocol.
- The reference calculation (alchemical free energies with GAFF, AM1-BCC charges and TIP3P water) uses no training data from this set; a candidate is trained on 80 percent of it. The comparison says whether a data-driven model reaches the accuracy of that physical model on these molecules, not whether it would outside them.
- 642 small neutral molecules. The notes of 583 entries say that no experimental uncertainty was available and a default value was assigned (0.6 kcal/mol for 459 entries), so differences well below that level are not meaningful.
- The measured values are public; a candidate that embeds them, or settings tuned on these folds, overfits. Treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
- The fingerprint random-forest seed scores 2.108 kcal/mol in 15 s on one thread; the reference calculation scores 1.542 on the same molecules.
