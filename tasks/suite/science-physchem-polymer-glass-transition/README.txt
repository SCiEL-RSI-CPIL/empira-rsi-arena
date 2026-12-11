# Glass-transition temperatures of homopolymers and binary copolymers

**Source collection:** [Physical chemistry and catalysis from the primary literature: source-based research tasks](../../papers/science-physical_chemistry.md)\
**Task id:** `science-physchem-polymer-glass-transition`\
**Protocol:** `recreated_verified`\
**Direction:** minimize\

## Task

Predict the experimental glass-transition temperature of homopolymers and random binary copolymers from the structure of their repeat units and the composition, on the authors' out-of-sample split of the dataset of Bhati et al. (599 training and 67 test polymers; no combination of repeat units in the test set occurs in training). The evaluator scores the root mean square error in kelvin on the test polymers.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_inputs, train_targets, test_inputs, info) -> list of len(test_inputs) floats: predicted glass-transition temperatures (K). Each input is {'smiles_a': repeat unit A, 'smiles_b': repeat unit B or None, 'percent_a', 'percent_b'}: a homopolymer (smiles_b None, percent_a 100) or a random binary copolymer A-random-B with the composition in per cent as given by the source (percent_a + percent_b = 100). Repeat-unit SMILES carry the two chain attachment points as the placeholder atoms [Th] and [Lr], exactly one of each. Experimental values of 315 homopolymers and 351 copolymers (Bhati et al. 2026) with the authors' out-of-sample split: 599 training and 67 test polymers, predicted in one call; no combination of repeat units in the test set occurs in training; info = {'task', 'property', 'unit', 'input', 'split', 'n_train', 'n_test'}. Returned predictions must be finite. Runs in a separate process that receives only these arguments (no held-out values), with one thread (OMP/MKL/OpenBLAS set to 1), at most 4 GB of memory, no network, no subprocesses and no read access to the repository or prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); the call must finish within 100 s of wall-clock time. Score: root mean square error on the 67 test polymers (K; minimize); MAE and R^2 are reported

## State of the art

Value recorded: test RMSE 14.26 K of the authors' ensemble model on the same 67 test polymers (Bhati et al. 2026, supplementary Table S1, column Ensemble: test R^2 0.982, RMSE 14.26, MAE 9.07, median absolute error 5.08; section 3.1: 'The best-performing model achieved a test RMSE of 14.26 K'). Recomputed here from the predictions published with the dataset, with this task's metric: RMSE 14.263 K, MAE 9.074 K, R^2 0.9816, median absolute error 5.075 K. Protocol-identical in data, split and metric; the published model was selected with five-fold cross-validation on the training set. The paper also reports test RMSEs of 28.63 K for a homopolymer-only model and 5.11 K for a copolymer-only model on splits that were not published.

Reference value: published value `14.26` (reviewed 2026-12-12).

- [Glass Transition Prediction of Binary Copolymers Across Large Chemical Spaces Using Machine Learning and Physics-Based Modeling](https://doi.org/10.3390/polym18141727)
- [Dataset of the same article (Zenodo)](https://doi.org/10.5281/zenodo.19242815)

Parameters: `{"task": "polymer_tg"}`

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `real_measurements`, verification `sampled`, reference `published_value`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `materials_science`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Predict the glass-transition temperature of homopolymers and copolymers from the chemical structure of their repeat units and the composition.

Why it matters: The glass transition separates rigid from rubbery behaviour and sets the temperature range in which a polymer can be used; predicting it for unseen monomers and compositions guides the design of coatings, elastomers and engineering plastics without synthesising each candidate.

- [Glass Transition Prediction of Binary Copolymers Across Large Chemical Spaces Using Machine Learning and Physics-Based Modeling](https://doi.org/10.3390/polym18141727): Main research objective: Predict the glass-transition temperature of binary copolymers across a large chemical space with models trained on experimental homopolymer and copolymer data, validated by molecular dynamics. Task connection: The task uses its experimental dataset, its published out-of-sample train/test labels and its test error.

The cited papers' main objective is the underlying problem the task scores; the local data, splits and limits are stated in the task's limitations.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- Train/test labels are those published with the dataset (column Train_Test_Label). Reference check (tests/test_science_physical_chemistry.py, validation/physical-chemistry-checks.json): the authors' published predictions for the 67 test polymers, rescored with this evaluator's metric, reproduce the test RMSE, MAE, R^2 and median absolute error of their Table S1 at the printed precision.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `py:sklearn`
- `file:data/physical_chemistry/polymer_tg/experimental_tg.json`

## Sources

- paper: https://doi.org/10.3390/polym18141727 (Bhati, Afzal, Chew, Browning and Halls, Polymers 18, 1727 (2026): experimental datasets (section 2.1: 301 homopolymers from Bicerano, 14 homopolymers and 351 random binary copolymers from Penzel et al.), out-of-sample 90/10 split (section 2.2), test errors (section 3.1; supplementary Table S1).)
- archive: https://doi.org/10.5281/zenodo.19242815 (Zenodo record 19242815: experimental_tg_prediction.csv (666 rows with Tg in K, the authors' predictions and the column Train_Test_Label); CC BY 4.0.)
- paper: https://doi.org/10.1016/S0032-3861(96)00521-6 (Penzel, Rieger and Schneider, Polymer 38, 325 (1997): source of the copolymer measurements, as cited by Bhati et al. (reference 2); not read here.)

## Limitations

- Small test set (67 polymers: 32 homopolymers with a single repeat unit and 35 rows of copolymer systems), so the score has a large sampling uncertainty.
- The copolymers are acrylates, methacrylates, styrene, acrylonitrile and vinyl chloride from one study; the homopolymers are chemically diverse, and half of the test rows contain a repeat unit that never occurs in training.
- The composition is given in per cent as in the source file, which does not state whether it is by weight or by mole.
- Glass-transition temperatures depend on molar mass, tacticity and measurement method, none of which is an input.
- The published reference model is an ensemble of graph networks selected with a commercial tool; its predictions are published and rescored here, its training is not reproduced.
- The held-out values are public in the source deposit; candidates or settings tuned on them overfit, so treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
