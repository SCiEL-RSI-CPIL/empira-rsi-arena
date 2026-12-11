# Octanol-water log P prediction: SAMPL6 Part II log P blind challenge

**Source collection:** [Open competitions and challenge series: source-based research tasks](../../papers/science-competitions.md)\
**Task id:** `competition-sampl6-logp`\
**Protocol:** `recreated_verified`\
**Direction:** minimize\

## Task

Predict the octanol-water partition coefficient log P of the 11 molecules of the SAMPL6 Part II log P blind prediction challenge from their SMILES strings. The molecules resemble fragments of protein kinase inhibitors; two are given as hydrochloride salts. The score is the root-mean-square error against the measured values, the statistic by which the challenge ranked submissions; lower is better. The measured values are not given to the predictor.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(smiles) -> list of floats, one predicted octanol-water log P per molecule, in the order given. smiles is the list of SMILES strings of the challenge's molecule file. The function is called once in a child process with one thread and about 50 s; it cannot read files outside the Python installation, start processes or use the network, and RDKit, NumPy, SciPy and scikit-learn can be imported. Predictions must be finite numbers in [-100, 100]. Score: the root-mean-square error against the measured log P values, which the candidate never receives, minimized.

## State of the art

The best blind submission of the SAMPL6 Part II log P challenge has RMSE 0.384 log units (0.3844476557348217 in the organisers' table): submission hmz0n, method name cosmotherm_FINE19, category Physical (QM). The organisers' statistics table ranks 91 blind submissions; no reference calculation of their wider table (105 rows) is better.

Reference value: best known value `0.3844476557348217` (reviewed 2026-12-12).

- [SAMPL6 Part II log P challenge: statistics table of the ranked submissions](https://github.com/samplchallenges/SAMPL6/blob/c661d3985af7fa0ba8c64a1774cfb2363cd31bda/physical_properties/logP/analysis_with_reassigned_categories/analysis_outputs/StatisticsTables/statistics.csv), SAMPL challenge organisers (Mobley Lab, UC Irvine) (2019)

Parameters: `{"challenge": "SAMPL6 Part II log P", "data": "sampl6_logp.json", "sha256": "60b41a38f7a02d5a83b61e5bd1479f34f6f1d1c026bbeaebb66ab3748ce28d90", "molecules": 11, "best_known": 0.3844476557348217, "tolerance": 1e-09}`

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `real_measurements`, verification `sampled`, reference `leaderboard`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **unreviewed**.


No qualifying paper whose main objective is this underlying scientific or real-world problem has been established in the evidence registry. A task's use in an agent/framework evaluation is insufficient. This label describes the available evidence, not proof that the task has no scientific value.

## Evaluation protocol

Locally implemented evaluator with recorded reference checks; consult the task-specific tests and evidence for their exact scope. This label alone does not establish reproduction of the paper's full experiment.

- Independent implementation of the challenge's RMSE. The candidate is called in a child process (chem_sandbox) that receives only the public inputs; it cannot read the prepared data directory or the repository, start processes or open sockets, and runs on one thread. The best solution published by the organisers was scored with this evaluator and reproduces the published value exactly (validation/human-results/competitions.json). The RMSE values of the submissions in the organisers' statistics table are recomputed from the organisers' collection of submitted predictions and agree to 1e-12 (all 91 for SAMPL6; 16 of 17 for SAMPL7, where one file name differs between the two tables; tests/test_science_competitions.py, when the tables are in the cache). The molecule file and the measurements come from the challenge repository (MIT licence), fetched and pinned by scripts/prepare_competitions.py.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `file:data/competitions/sampl6_logp.json`

## Sources

- repository: https://github.com/samplchallenges/SAMPL6/tree/c661d3985af7fa0ba8c64a1774cfb2363cd31bda (Challenge repository (MIT licence): physical_properties/logP/molecule_ID_and_SMILES.csv (the 11 challenge molecules as given to participants), experimental_data/logP_experimental_values.csv (measured log P, mean and standard error) and logP_challenge_instructions.md; README of the logP folder (11 molecules, blind challenge).)
- benchmark: https://github.com/samplchallenges/SAMPL6/blob/c661d3985af7fa0ba8c64a1774cfb2363cd31bda/physical_properties/logP/analysis_with_reassigned_categories/analysis_outputs/StatisticsTables/statistics.csv (Organisers' evaluation of the blind submissions: 91 rows with RMSE, MAE and further statistics; lowest RMSE 0.3844476557348217 (submission hmz0n, cosmotherm_FINE19). The predictions of every submission are in analysis_outputs/logP_submission_collection.csv of the same folder.)
- paper: https://doi.org/10.1007/s10822-020-00295-0 (Isik, Bergazin, Fox, Rizzi, Chodera and Mobley (2020), Assessing the accuracy of octanol-water partition coefficient predictions in the SAMPL6 Part II log P Challenge, J. Comput. Aided Mol. Des. 34, 335-370: the challenge's overview paper as cited in the repository README (the paper itself was not read for this task).)

## Limitations

- The test set has 11 molecules and every evaluation returns the error on all of them, so a search that reads its scores can fit the measured values; a low score is evidence of a good predictor only if the candidate was not tuned on these scores. The challenge was blind: participants never saw the measurements.
- The measured values are public (challenge repository and papers), so a candidate can reproduce them by embedding them; the score measures the returned numbers, not how they were obtained. Physical models that need quantum-chemistry or molecular-dynamics programs cannot run inside the one-minute, single-thread evaluation.
- Only the point predictions are scored (RMSE); the challenge also asked for uncertainty estimates and reported further statistics.
- The seed (Wildman-Crippen log P from RDKit) has RMSE 0.518.
- The candidate's scoring call runs in a child process that hides the data directory and the repository (defence in depth for honest program search, not a security boundary); the evaluator never imports the candidate, so its module-level code runs only in that child process.
