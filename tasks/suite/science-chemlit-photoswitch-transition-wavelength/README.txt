# Absorption wavelengths of molecular photoswitches

**Source collection:** [Chemistry from the primary literature: molecular property and reactivity prediction: source-based research tasks](../../papers/science-chemistry_literature.md)\
**Task id:** `science-chemlit-photoswitch-transition-wavelength`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Predict the experimental wavelength (nm) of the pi-pi* absorption band of the E isomer of azo photoswitch molecules from their structure, on the 392 measurements of the photoswitch dataset of Griffiths et al. with a fixed five-fold cross-validation. The evaluator scores the mean absolute error of the out-of-fold predictions over all measurements.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_molecules, train_values, test_molecules, info) -> list of len(test_molecules) floats: predicted wavelengths in nm. The 392 measured pi-pi* transition wavelengths of the E isomers in the photoswitch dataset of Griffiths et al. (2022), a collection of azo photoswitch molecules; molecule = {'smiles', 'name' (empty)}. Called once for each of five fixed folds: a call gets the other four folds with their values as training data and the held-out fold without values; info = {'dataset', 'property', 'unit', 'metric', 'fold', 'n_folds', 'n_train', 'n_test'}. Rows that are the same molecule (measured in different solvents) are in the same fold. Every call runs in a fresh child process that receives only these arguments (no held-out values), on one thread (OMP/MKL/OpenBLAS set to 1; CPU time is limited to the wall-clock limit plus 30 s), with at most 3 GB of memory, no network, no subprocesses and no read access to the repository or the prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); the five calls together must finish within 100 s of wall-clock time and one call within 40 s. Score: mean absolute error in nm of the pooled out-of-fold predictions for all 392 measurements (minimize); MAE, RMSE, R^2, correlations, the error of each fold and the error of the training-mean predictor are reported, and the MAE on the molecules for which the source file also has TD-DFT wavelengths

## State of the art

Published value, not protocol-identical: the dataset's authors report a mean absolute error of 13.3 nm (RMSE 20.9 nm, R^2 0.90) for a Gaussian process with a Tanimoto kernel on fragprints on this property (repository README). It is the error under the article's own protocol, the mean over 20 random 80/20 train/test splits of the measurements (train_test_split(X, y, test_size=0.2, random_state=i) for i = 0..19 in property_prediction/predict_with_GPR.py of the dataset repository; the article states the 20 random 80/20 splits), not under this task's protocol of five fixed folds grouped by molecule with the error pooled over all out-of-fold predictions. It has not been recomputed on these folds, so a score of this task is compared with it, not ranked against it. Physical reference: for subsets of the molecules the article's Table 1 gives TD-DFT errors of 16.5 +/- 1.6 nm (CAM-B3LYP, 99 molecules) and 26.0 +/- 1.8 nm (PBE0, 114 molecules), and 15.3 +/- 1.4 and 15.5 +/- 1.3 nm for its multioutput Gaussian process on the same subsets; from the pinned file the TD-DFT wavelengths score 18.9 nm (CAM-B3LYP, 117 measurements) and 26.6 nm (PBE0, 114 measurements). No best-known value is recorded; later work may report lower errors.

Reference value: published value `13.3` (reviewed 2026-12-12).

- [Data-driven discovery of molecular photoswitches with multioutput Gaussian processes](https://doi.org/10.1039/D2SC04306H)
- [The Photoswitch Dataset (repository README)](https://github.com/Ryan-Rhys/The-Photoswitch-Dataset/tree/e30d68287d7803bc0199604e2693ef50b5ee6b3b)

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `real_measurements`, verification `sampled`, reference `none`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Predict at which wavelengths the isomers of a molecular photoswitch absorb light, from the molecule's structure.

Why it matters: Photoswitches are useful when the absorption bands of their isomers are separated and shifted to the red (selective switching, less ultraviolet damage, deeper tissue penetration in photopharmacology); predicting the band positions replaces synthesis or lengthy TD-DFT calculations when candidates are screened.

- [Data-driven discovery of molecular photoswitches with multioutput Gaussian processes](https://doi.org/10.1039/D2SC04306H): Main research objective: Curate experimental photophysical data of 405 photoswitches, predict their transition wavelengths with Gaussian processes at an accuracy comparable to TD-DFT, and use the model to find and synthesise new photoswitch motifs. Task connection: The task predicts the article's most populated target, the pi-pi* wavelength of the E isomer, on the article's dataset with its metric.

The cited article's main objective is the prediction the task scores; the local split and the limits of the TD-DFT comparison are stated in the task's limitations.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- The source defines no split; the five folds are fixed at preparation by ordering the groups that must stay together by a salted SHA-256 of their key and dealing them to the folds in turn (chemlit_sources.fold_assignment), and are part of the hash-locked prepared file. The article evaluates on 20 random 80/20 splits of the rows (seeded, random_state 0 to 19, in the dataset repository's property_prediction scripts) and reports the mean test error; five folds give five 80/20 splits in which every measurement is held out once and the rows of one molecule stay together. The published machine-learning error belongs to the article's protocol, not to these folds: it is compared, not reproduced (not protocol-identical). The TD-DFT wavelengths in the source file are scored on the molecules that have them; they do not reproduce the article's TD-DFT table exactly, because the article used a different selection of molecules (see the task's limitations).

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `py:sklearn`
- `file:data/chemistry_literature/photoswitch.json`

## Sources

- paper: https://doi.org/10.1039/D2SC04306H (Griffiths et al., 'Data-driven discovery of molecular photoswitches with multioutput Gaussian processes', Chem. Sci. 13, 13541-13551 (2022), CC BY 3.0: section 2 (dataset; 392 labels for the E isomer pi-pi* wavelength), Fig. 2 caption (20 random 80/20 train/test splits, MAE), Table 1 (comparison with TD-DFT). Read in PMC9682911.)
- repository: https://github.com/Ryan-Rhys/The-Photoswitch-Dataset/tree/e30d68287d7803bc0199604e2693ef50b5ee6b3b (dataset/photoswitches.csv (405 molecules), README section 'Property Prediction' (errors of the Gaussian process with Tanimoto kernel on fragprints for the task e_iso_pi) and property_prediction/predict_with_GPR.py (the protocol of those errors: 20 splits, train_test_split(X, y, test_size=0.2, random_state=i) for i = 0..19, mean of the 20 test errors) at the pinned commit; MIT licence.)

## Limitations

- The source defines no fixed split. The article's own protocol is 20 random 80/20 train/test splits of the measurements, made in the dataset repository's property_prediction scripts by train_test_split(X, y, test_size=0.2, random_state=i) for i = 0..19, with the mean of the 20 test errors reported. This task uses five fixed folds in which the rows of one molecule stay together and scores the error of the pooled out-of-fold predictions. The published machine-learning error is therefore a published value that is not protocol-identical: it was obtained under the article's protocol, not on these folds, and it has not been recomputed here.
- Wavelengths measured in different solvents are pooled, as in the article, and the solvent is not given to the candidate; nine molecules occur twice (seven of them with two different wavelengths), and both rows are kept in one fold.
- The TD-DFT comparison is not like for like with the article's Table 1: the pinned file has CAM-B3LYP wavelengths for 117 of the 392 measurements and PBE0 wavelengths for 114, while the article's table uses 99 and 114 molecules chosen with one measurement per molecule. The values recomputed from the file (18.9 and 26.6 nm) therefore differ from the published 16.5 and 26.0 nm.
- 392 measurements of one family of chromophores (azo photoswitches); the score says nothing about other chromophores.
- The measured values are public; a candidate that embeds them, or settings tuned on these folds, overfits. Treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
- The fingerprint random-forest seed scores 15.07 nm in 11 s on one thread.
