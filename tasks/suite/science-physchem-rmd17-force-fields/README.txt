# Molecular force fields for aspirin and ethanol from 1,000 configurations (revised MD17)

**Source collection:** [Physical chemistry and catalysis from the primary literature: source-based research tasks](../../papers/science-physical_chemistry.md)\
**Task id:** `science-physchem-rmd17-force-fields`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Learn the potential-energy surface of aspirin and of ethanol from 1,000 molecular-dynamics configurations with density-functional energies and forces each, and predict energies and forces for 1,000 held-out configurations of the authors' first split of the revised MD17 dataset. The evaluator scores the mean absolute error of the predicted force components, averaged over the two molecules.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

fit_predict(train, test_coords, info) -> {'energies': list of n_test floats, 'forces': n_test x n_atoms x 3 nested list}. Revised MD17 (Christensen and von Lilienfeld 2020), the authors' first split: train = {'coords': 1000 x n_atoms x 3 (Angstrom), 'energies': 1000 total energies (kcal/mol), 'forces': 1000 x n_atoms x 3 (kcal/mol/Angstrom)} computed with PBE/def2-SVP; test_coords = 1000 x n_atoms x 3 coordinates of the held-out configurations; info = {'molecule', 'atomic_numbers' (atom order of all arrays), 'n_train', 'n_test', 'units', 'level_of_theory'}. Called once for aspirin (21 atoms) and once for ethanol (9 atoms), each in a fresh process. Runs in a separate process that receives only these arguments (no held-out values), with one thread (OMP/MKL/OpenBLAS set to 1), at most 4 GB of memory, no network, no subprocesses and no read access to the repository or prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); both calls together must finish within 100 s of wall-clock time. Returned arrays must be finite and of the stated shapes. Score: mean over the two molecules of the mean absolute error of the predicted force components on the 1000 test configurations (kcal/mol/Angstrom; minimize); energy errors are reported but not scored

## State of the art

Published force MAEs for aspirin and ethanol with 1,000 training configurations. Value recorded: MACE, 6.6 and 2.1 meV/Angstrom (Batatia et al. 2022, Table 1), which is 0.1522 and 0.0484 kcal/mol/Angstrom with 1 kcal/mol = 43.3641 meV, mean 0.1003; it is the lowest value read, not a verified best, and it is not protocol-identical (950 training and 50 validation configurations; the split and test subset are not stated in the table). The same table lists Allegro 7.3 and 2.1, NequIP 8.2 and 2.8, BOTNet 8.5 and 3.2, GemNet 9.5 and 3.6, ACE 17.9 and 7.3, FCHL 20.9 and 6.2, ANI 40.6 and 13.4 and GAP 44.9 and 18.1 meV/Angstrom. Closest protocol: the FCHL19 kernel model of the dataset paper, trained on energies and forces of 1,000 configurations of the authors' splits, 0.481 and 0.144 kcal/mol/Angstrom (mean 0.3125; Christensen and von Lilienfeld 2020, Table S1, five folds, whereas this task scores split 1); trained on energies only it gives 3.042 and 1.049 (mean 2.046).

Reference value: published value `0.1003` (reviewed 2026-12-12).

- [MACE: Higher Order Equivariant Message Passing Neural Networks for Fast and Accurate Force Fields](https://arxiv.org/abs/2206.07697)
- [On the role of gradients for machine learning of molecular energies and forces](https://arxiv.org/abs/2007.09593)
- [E(3)-equivariant graph neural networks for data-efficient and accurate interatomic potentials](https://arxiv.org/abs/2101.03164)

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `public_benchmark`, verification `sampled`, reference `none`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Learn the potential-energy surface of a molecule from a small number of quantum-chemical calculations accurately enough to predict the forces on its atoms.

Why it matters: Forces of quantum-chemical accuracy at the cost of a force field make long molecular-dynamics simulations of reactions, spectra and thermodynamics possible; how many reference calculations a model needs decides whether such simulations are affordable.

- [On the role of gradients for machine learning of molecular energies and forces](https://doi.org/10.1088/2632-2153/abba6f): Main research objective: Quantify how energy and force labels determine the accuracy of machine-learned molecular energies and forces, and provide a low-noise recomputation of the MD17 trajectories for that purpose. Task connection: The task uses its revised MD17 data for aspirin and ethanol, its first published split and its error measure.
- [E(3)-equivariant graph neural networks for data-efficient and accurate interatomic potentials](https://doi.org/10.1038/s41467-022-29939-5): Main research objective: Build interatomic potentials that reach high force accuracy from few reference calculations. Task connection: It reports force errors on revised MD17 with 1,000 configurations per molecule, the setting of this task.

The cited papers' main objective is the underlying problem the task scores; the local data, splits and limits are stated in the task's limitations.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- Split 1 of the five index files the authors published with the dataset (figshare record version 4); the indices are used as zero-based row numbers of the trajectory arrays, which is consistent with their range (11 to 99987 over all ten files; the shortest trajectory has 99988 rows). The metric is the component-wise force MAE of the literature tables. No published model is re-run here; published errors are compared, not reproduced.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `file:data/physical_chemistry/rmd17/aspirin.json`
- `file:data/physical_chemistry/rmd17/ethanol.json`

## Sources

- paper: https://doi.org/10.1088/2632-2153/abba6f (Christensen and von Lilienfeld, Mach. Learn.: Sci. Technol. 1, 045018 (2020): revised MD17 dataset (section 4.3.1), learning curves of energy and force errors up to 1,000 training configurations (section 3.2, Fig. 2, Table S1).)
- paper: https://arxiv.org/abs/2007.09593 (Open version of the same article, read for section 4.3.1 and Table S1 (rows Aspirin and Ethanol, column 1000).)
- archive: https://doi.org/10.6084/m9.figshare.12672038.v4 (Revised MD17 dataset (rMD17), version 4: rmd17_aspirin.npz, rmd17_ethanol.npz, index_train_01.csv, index_test_01.csv (CC0 1.0).)
- paper: https://arxiv.org/abs/2206.07697 (Batatia et al., MACE (NeurIPS 2022): Table 1, rows Aspirin and Ethanol, force MAEs of MACE, Allegro, BOTNet, NequIP, GemNet, ACE, FCHL, GAP and ANI with 1,000 training configurations; appendix A.5.1 (950 training and 50 validation configurations).)
- paper: https://arxiv.org/abs/2101.03164 (Batzner et al., NequIP (Nat. Commun. 13, 2453 (2022)): Methods, 'revised MD-17' (950 training and 50 validation configurations sampled from the full dataset, test on all remaining configurations).)

## Limitations

- Two molecules and one of the five published splits; the dataset paper reports five-fold values, so a single split carries the sampling noise of 1,000 test configurations.
- The configurations come from one molecular-dynamics trajectory at 500 K per molecule (correlated samples near equilibrium); accuracy here says nothing about bond breaking, other molecules, or the stability of simulations run with the fitted force field.
- Energies are returned and reported but not scored; only force components enter the score.
- Published values are compared, not reproduced: no published model is re-run here, and the neural-network values use 950 of the 1,000 training configurations for fitting and 50 for validation.
- The split indices are used as zero-based row numbers; the deposit does not state the convention, and the choice is supported only by the range of the indices.
- The wall-clock budget (100 s on one thread for both molecules) excludes the long trainings behind the best published models.
- The held-out values are public in the source deposit; candidates or settings tuned on them overfit, so treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
