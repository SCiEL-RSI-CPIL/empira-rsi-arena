# Activation energies of gas-phase elementary reactions

**Source collection:** [Chemistry from the primary literature: molecular property and reactivity prediction: source-based research tasks](../../papers/science-chemistry_literature.md)\
**Task id:** `science-chemlit-reaction-barrier-heights`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Predict the activation energy (kcal/mol) of gas-phase elementary organic reactions from the atom-mapped reactant and product, on the 11961 reactions computed by Grambow, Pattanaik and Green at the wB97X-D3/def2-TZVP level, with a fixed five-fold cross-validation in which the reactants of the held-out reactions never occur in training. The evaluator scores the mean absolute error of the out-of-fold predictions over all reactions.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_reactions, train_values, test_reactions, info) -> list of len(test_reactions) floats: predicted activation energies in kcal/mol. The 11961 gas-phase elementary reactions of Grambow, Pattanaik and Green (2020), molecules with up to seven C, N and O atoms, activation energy = transition state minus reactant at wB97X-D3/def2-TZVP including zero-point energy; reaction = {'reactant', 'product'}: atom-mapped SMILES with explicit hydrogens (a map number marks the same atom on both sides; a product can have several fragments). Called once for each of five fixed folds: a call gets the other four folds with their values as training data and the held-out fold without values; info = {'dataset', 'property', 'unit', 'metric', 'fold', 'n_folds', 'n_train', 'n_test'}. All reactions of one reactant, and a reaction and its exact reverse, are in the same fold, so the reactants of the held-out reactions never occur as training reactants. Every call runs in a fresh child process that receives only these arguments (no held-out values), on one thread (OMP/MKL/OpenBLAS set to 1; CPU time is limited to the wall-clock limit plus 30 s), with at most 3 GB of memory, no network, no subprocesses and no read access to the repository or the prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); the five calls together must finish within 100 s of wall-clock time and one call within 40 s. Score: mean absolute error in kcal/mol of the pooled out-of-fold predictions for all 11961 reactions (minimize); RMSE, R^2, correlations, the error of each fold and the error of the training-mean predictor are reported

## State of the art

No value has been published for this protocol (forward reactions only, five folds grouped by reactant, no pretraining data). Published comparison values on the same wB97X-D3 activation energies with the reverse reactions added and pretraining on B97-D3 data: Grambow, Pattanaik and Green (2020) report a test MAE of 1.7 +/- 0.1 kcal/mol (RMSE 3.4 +/- 0.3) for a reactant-scaffold split with ten folds; Heid and Green (2022), who keep each forward/reverse pair in one set, report test MAEs of 4.25 +/- 0.19 (condensed-graph-of-reaction network, optimised), 4.84 +/- 0.29 (default), 5.26 +/- 0.15 and 6.35 +/- 0.26 (the network of Grambow et al., optimised and default) and 7.55 +/- 0.48 (best fingerprint model), and 25.1 for predicting the mean. Later work may report lower values.

Reference value: no documented value for this finite instance (reviewed 2026-12-12).

- [Deep Learning of Activation Energies](https://doi.org/10.1021/acs.jpclett.0c00500)
- [Machine Learning of Reaction Properties via Learned Representations of the Condensed Graph of Reaction](https://doi.org/10.1021/acs.jcim.1c00975)
- [Reactants, products, and transition states of elementary chemical reactions based on quantum chemistry](https://doi.org/10.1038/s41597-020-0460-4)

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `public_benchmark`, verification `sampled`, reference `none`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Predict the activation energy of an elementary chemical reaction from its reactant and product without locating the transition state.

Why it matters: Activation energies decide which reactions are fast enough to matter; automatic reaction-mechanism generation and synthesis planning need them for very many reactions, and a transition-state search for each is expensive.

- [Deep Learning of Activation Energies](https://doi.org/10.1021/acs.jpclett.0c00500): Main research objective: Predict activation energies of gas-phase organic reactions from reactant and product graphs with a deep learning model trained on quantum-chemical data. Task connection: The task scores the same prediction on the same wB97X-D3 activation energies (forward reactions), with a split that separates reactants.
- [Reactants, products, and transition states of elementary chemical reactions based on quantum chemistry](https://doi.org/10.1038/s41597-020-0460-4): Main research objective: Generate about 12000 elementary reactions with optimised transition states and activation energies by automated potential-energy-surface exploration, to enable quantitative reaction prediction. Task connection: The task uses this data set's activation energies and atom-mapped reactions unchanged.

The cited articles' main objective is the quantitative prediction of activation energies; the differences between this protocol and the published experiments are stated in the task's limitations.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- The source defines no split; the five folds are fixed at preparation by ordering the groups that must stay together by a salted SHA-256 of their key and dealing them to the folds in turn (chemlit_sources.fold_assignment), and are part of the hash-locked prepared file. Groups are reactants (RDKit canonical SMILES without atom maps), merged when a reaction and its reverse are both present. Published models were trained with the reverse reactions added, pretrained on lower-level data and tested on scaffold splits, so their errors are compared, not reproduced.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `py:sklearn`
- `file:data/chemistry_literature/barriers.json`

## Sources

- paper: https://doi.org/10.1038/s41597-020-0460-4 (Grambow, Pattanaik and Green, 'Reactants, products, and transition states of elementary chemical reactions based on quantum chemistry', Sci. Data 7, 137 (2020), CC BY 4.0: the data set and how activation energies were obtained.)
- archive: https://doi.org/10.5281/zenodo.3715478 (Zenodo record 3715478, version 1.0.1, file wb97xd3.csv (columns idx, rsmi, psmi, ea, dh; 11961 reactions); CC BY 4.0.)
- paper: https://doi.org/10.1021/acs.jpclett.0c00500 (Grambow, Pattanaik and Green, 'Deep Learning of Activation Energies', J. Phys. Chem. Lett. 11, 2992-2997 (2020), CC BY: the paragraph on the data split and results (reactant-scaffold split, ten folds of 85/5/10, reverse reactions added, pretraining on B97-D3 data; test MAE and RMSE). Read in PMC7311089.)
- paper: https://doi.org/10.1021/acs.jcim.1c00975 (Heid and Green, 'Machine Learning of Reaction Properties via Learned Representations of the Condensed Graph of Reaction', J. Chem. Inf. Model. 62, 2101-2110 (2022), CC BY 4.0: Table 1 (data set, split type, error of the mean predictor), the paragraph on data splits, and Table 2 (test MAE and RMSE of five models on the wB97X-D3 activation energies). Read in PMC9092344.)

## Limitations

- The source defines no split. This task keeps all reactions of one reactant (and a reaction with its exact reverse) in one fold; the published models were trained on forward and reverse reactions (about 24000), pretrained on the lower-level B97-D3 reactions of the same source and tested on scaffold splits of the reactant with 80 to 85 percent training data. Their errors are comparison values, not results of this protocol, and a candidate here has neither the reverse reactions nor the pretraining data.
- A product of one reaction can be the reactant of a reaction in another fold (220 products are also reactants); only exact forward/reverse pairs are kept together.
- The labels are density-functional results for one conformer per species, not measurements; the authors of the source quote an RMSE of 2.28 kcal/mol for the functional against more accurate reference data, so errors below that level say little about real barriers.
- The candidate has 100 s of one CPU thread for five folds, which excludes the graph neural networks behind the published values unless they are made very small.
- The activation energies are public; a candidate that embeds them, or settings tuned on these folds, overfits. Treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
- The difference-fingerprint random-forest seed scores 11.66 kcal/mol in 31 s on one thread; predicting the training mean scores 18.04.
