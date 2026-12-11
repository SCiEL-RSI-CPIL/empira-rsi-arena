# Adsorption energies of H, O and OH on metal and intermetallic surfaces

**Source collection:** [Physical chemistry and catalysis from the primary literature: source-based research tasks](../../papers/science-physical_chemistry.md)\
**Task id:** `science-physchem-intermetallic-adsorption-energy`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Predict density-functional adsorption energies of hydrogen and of oxygen and hydroxyl on strained and unstrained surfaces of pure metals and binary intermetallic compounds from tabulated site and composition descriptors (data of Martinez-Alonso et al.). Each of the two tables has a fixed 85/15 split with all pure metals in training. The evaluator scores the mean of the two test mean absolute errors in electronvolts.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_inputs, train_targets, test_inputs, info) -> list of len(test_inputs) floats: predicted DFT adsorption energies (eV). Each input describes one adsorbate on one site of a pure-metal or binary intermetallic surface (Martinez-Alonso et al. 2024): {'adsorbate': 'H', 'O' or 'OH', 'material' (formula, e.g. 'Pt3Ti'), 'binding_site' (site label, e.g. 'fccAAB'), 'biaxial_strain_percent', 'psi' (electronic site descriptor), 'outer_electrons_a', 'outer_electrons_b', 'unit_cell_volume', 'wen' (weighted electronegativity), 'wie' (weighted first ionisation energy), 'war' (weighted atomic radius), 'gcn' (generalised coordination number)}. Called once for the hydrogen table (783 training, 138 test rows) and once for the oxygen/hydroxyl table (1444 training, 255 test rows), each in a fresh process; all pure-metal rows are training rows and every test material also has training rows (other sites or strains); info = {'task', 'property', 'unit', 'input', 'split' ('hydrogen' or 'oxygen_hydroxyl'), 'n_train', 'n_test'}. Returned predictions must be finite. Runs in a separate process that receives only these arguments (no held-out values), with one thread (OMP/MKL/OpenBLAS set to 1), at most 4 GB of memory, no network, no subprocesses and no read access to the repository or prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); both calls together must finish within 100 s of wall-clock time. Score: mean of the two test mean absolute errors (eV; minimize); RMSE and R^2 are reported per table

## State of the art

Value recorded: 0.125 eV, the mean of the paper's test MAEs of 0.07 eV for hydrogen and 0.18 eV for oxygen and hydroxyl (Martinez-Alonso et al. 2024, accepted manuscript, text at Fig. 5 and Fig. 5 panels: R^2 0.95 and 0.98, RMSE 0.11 and 0.27 eV), obtained with tuned ExtraTrees regressors on a random 85/15 split with all pure metals in training. Not protocol-identical: the paper's test rows are unpublished and this task draws its own 15 per cent. The paper adds that a Gaussian process gave MAEs about 0.2 eV higher. Recomputed here: ExtraTrees regressors with the paper's hyperparameters (supplementary Table S3), trained and tested on this task's split, give 0.139 eV for hydrogen and 0.288 eV for oxygen and hydroxyl (mean 0.214 eV), so this split is harder than the published one and the published value is an optimistic comparison. Later work may report lower errors.

Reference value: published value `0.125` (reviewed 2026-12-12).

- [Application of machine learning to discover new intermetallic catalysts for the hydrogen evolution and the oxygen reduction reactions](https://doi.org/10.1039/D4CY00491D)
- [Accepted manuscript and datasets of the same article (Zenodo)](https://doi.org/10.5281/zenodo.11486422)

Parameters: `{"task": "adsorption"}`

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `public_benchmark`, verification `sampled`, reference `none`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Predict the adsorption energies of reaction intermediates (H, O, OH) on metal and intermetallic surfaces from descriptors of the site and the composition.

Why it matters: Adsorption energies of H and of O/OH are the activity descriptors of the hydrogen evolution and oxygen reduction reactions; predicting them without a density-functional calculation for every surface allows screening for catalysts that use less platinum.

- [Application of machine learning to discover new intermetallic catalysts for the hydrogen evolution and the oxygen reduction reactions](https://doi.org/10.1039/D4CY00491D): Main research objective: Compute adsorption energies of H, O and OH on pure metals and binary intermetallics under strain and train models on them to find new intermetallic catalysts. Task connection: The task uses its two released tables, its descriptors and its 85/15 protocol with pure metals in training.

The cited papers' main objective is the underlying problem the task scores; the local data, splits and limits are stated in the task's limitations.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- The paper used a random 85/15 split with all pure metals in training and did not publish its indices. This task keeps both properties with a fixed split: pure metals are training rows, the remaining rows are ordered by the SHA-256 of '<table>:<row number>' and the first round(0.15 N) form the test set. The paper's second constraint (sites made only of an element without a pure-metal entry stay in training) is not applied because it cannot be reconstructed unambiguously from the released tables. Published errors are compared, not reproduced.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:sklearn`
- `file:data/physical_chemistry/adsorption/hydrogen.json`
- `file:data/physical_chemistry/adsorption/oxygen_hydroxyl.json`

## Sources

- paper: https://doi.org/10.1039/D4CY00491D (Martinez-Alonso, Vassilev-Galindo, Comer, Abild-Pedersen, Winther and LLorca, Catal. Sci. Technol. 14, 3784 (2024): databases of H and of O/OH adsorption energies, descriptors, random-forest models with an 85/15 split (Methods, 'Machine Learning'), test errors (Fig. 5 and text).)
- archive: https://doi.org/10.5281/zenodo.11486422 (Zenodo record 11486422: Dataset_Eads_H.json (921 rows), Dataset_Eads_O-OH.json (1,699 rows), the accepted manuscript and supporting.pdf (Tables S2 and S3); CC BY 4.0.)

## Limitations

- The paper's split indices are unpublished; this task uses its own fixed 85/15 split with pure metals in training, so published errors are a comparison, not a reproduction target.
- Test rows share their material, and often their site at another strain, with training rows; the score measures interpolation within the computed compounds, not the discovery of new ones.
- Density-functional energies (the paper assumes an error of about 0.1 eV) on ideal slabs; no coverage, solvent or potential effects.
- The hydrogen table has 921 rows, while the paper's text gives 942 entries and its Table S2 sums to 924.
- Descriptor values are taken as released; their construction (for example the site descriptor psi) is described in the paper and not recomputed here.
- The held-out values are public in the source deposit; candidates or settings tuned on them overfit, so treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
