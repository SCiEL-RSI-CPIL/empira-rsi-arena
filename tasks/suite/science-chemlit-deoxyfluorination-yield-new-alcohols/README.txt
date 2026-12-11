# Deoxyfluorination yields for alcohols outside the screen

**Source collection:** [Chemistry from the primary literature: molecular property and reactivity prediction: source-based research tasks](../../papers/science-chemistry_literature.md)\
**Task id:** `science-chemlit-deoxyfluorination-yield-new-alcohols`\
**Protocol:** `recreated`\
**Direction:** minimize\

## Task

Predict the yields of the deoxyfluorination of alcohols with sulfonyl fluorides for five alcohols that are not in the training data, from the 640 screening reactions of Nielsen et al. (32 alcohols, 4 bases, 5 sulfonyl fluorides). The evaluator scores the root-mean-square error of the predicted yields (percent) over the 100 reactions of the held-out alcohols.

Source-derived local benchmark; the exact objective and adaptations are specified below.

## Candidate interface

predict(train_reactions, train_yields, test_reactions, info) -> list of len(test_reactions) floats: predicted yields in percent. Deoxyfluorination of alcohols with sulfonyl fluorides and a base (Nielsen et al. 2018); reaction = {'alcohol', 'base', 'sulfonyl_fluoride' (the article's labels), 'alcohol_smiles', 'base_smiles', 'sulfonyl_fluoride_smiles', 'descriptors': {name: value} with the article's 23 computed and categorical descriptors}. One call: the 640 screening reactions (32 alcohols x 4 bases x 5 sulfonyl fluorides) with their yields are the training set and the 100 reactions of five alcohols that do not occur in training are the test set; info = {'dataset', 'property', 'unit', 'metric', 'n_train', 'n_test', 'descriptor_names'}. Every call runs in a fresh child process that receives only these arguments (no held-out values), on one thread (OMP/MKL/OpenBLAS set to 1; CPU time is limited to the wall-clock limit plus 30 s), with at most 3 GB of memory, no network, no subprocesses and no read access to the repository or the prepared data; numpy, scipy, scikit-learn and RDKit are importable (pandas only where the environment provides it; it is not a requirement of the task); wall-clock limit 90 s. Score: root-mean-square error in percent yield over the 100 test reactions (minimize); MAE, R^2, correlations, the RMSE of each test alcohol and the error of the training-mean predictor are reported

## State of the art

No pooled value has been published for the 100 validation reactions. Nielsen et al. (2018) report for their random forest an RMSE of 8-13 percent yield for the validation alcohols 1ag-1ai and about 20 percent for 1aj and 1ak (trained on the screening data), and 7.4 percent on 192 screening reactions held out at random. A re-run of that approach in this library (random forest with 500 trees on the article's 23 descriptors, trained on the 640 screening reactions, scikit-learn) scores 16.78 percent on the 100 validation reactions, with 13.0, 11.4, 14.0, 16.7 and 25.2 percent for 1ag-1ak. Later work may report lower values.

Reference value: no documented value for this finite instance (reviewed 2026-12-12).

- [Deoxyfluorination with Sulfonyl Fluorides: Navigating Reaction Space with Machine Learning](https://doi.org/10.1021/jacs.8b01523)

## Labels

Scientific contribution: `method` (tier 2); artifact `model`, domain `natural_science`, data `real_measurements`, verification `sampled`, reference `none`, resources `cpu`. See [docs/LABELS.md](../../docs/LABELS.md).

Research area: `chemistry`.

## Importance to science

A task is important to science when it addresses a substantive scientific or real-world problem, and a cited research paper's main objective is to solve that problem or advance understanding of it. The evidence must explain why the problem matters and how the local task represents it. Using a task to evaluate an agent, framework, or general-purpose model, or citing only a benchmark, dataset, or tool, does not establish scientific importance.

Evidence status: **supported**.

Underlying problem: Predict the yield of a deoxyfluorination for an alcohol that has not been tested, for each combination of sulfonyl fluoride reagent and base.

Why it matters: Converting alcohols into alkyl fluorides is a common step in the synthesis of pharmaceuticals and agrochemicals, and the best reagent and base depend strongly on the alcohol; a model that predicts yields for a new substrate saves the screening experiments.

- [Deoxyfluorination with Sulfonyl Fluorides: Navigating Reaction Space with Machine Learning](https://doi.org/10.1021/jacs.8b01523): Main research objective: Show that sulfonyl fluorides fluorinate diverse alcohols and that a random forest trained on 640 screening reactions predicts high-yielding conditions for new substrates. Task connection: The task uses the article's screening reactions as training data and its five validation alcohols as the test set.

The cited article's objective includes exactly the prediction the task scores; the size of the test set and the form of the published values are stated in the task's limitations.

## Evaluation protocol

Locally implemented or adapted evaluator for the cited task or benchmark. Data sources, generated instances, evaluation budgets and protocol differences are specified in the candidate contract, requirements and notes; scores are not automatically comparable with published results.

- The split is the article's: its 640 screening reactions train, the reactions of its validation alcohols 1ag-1ak test; the preparation checks that no test alcohol occurs in training. The article reports the error of each validation alcohol as a range and publishes no predictions, so its values are compared, not reproduced; a re-run of its approach with scikit-learn is recorded in validation/chemistry-literature-checks.json.

## Run

```
python evaluator.py initial_program.py
```

The evaluator prints a JSON result with `combined_score` (the value SCiEL maximizes), `score` (the task metric in its own direction), `valid` and `error`. `config.yaml` is a ready SCiEL configuration; copied SCiEL examples keep their upstream configuration.

## Requirements

- `py:numpy`
- `py:rdkit`
- `py:sklearn`
- `file:data/chemistry_literature/deoxyfluorination.json`

## Sources

- paper: https://doi.org/10.1021/jacs.8b01523 (Nielsen, Ahneman, Riera and Doyle, 'Deoxyfluorination with Sulfonyl Fluorides: Navigating Reaction Space with Machine Learning', J. Am. Chem. Soc. 140, 5004-5008 (2018): pages 5006-5007 and Figure 3 (640 screening reactions, random forest on computed and categorical descriptors, test RMSE on 192 held-out screening reactions, validation with substrates 1ag-1ak that do not appear in the training set). Read in the authors' copy at doyle.chem.ucla.edu.)
- repository: https://github.com/beef-broccoli/ochem-data/tree/e739f4d4d2002218fd225de5e8b2e6c235cabd6b/deoxyF (rxns/dft_from_paper/train.csv (640 reactions), rxns/dft_from_paper/test.csv (100 reactions of alcohols 1ag-1ak) and rxns/smiles.csv at the pinned commit; compilation of the article's data under CC BY 4.0.)

## Limitations

- The test set is 100 reactions of five alcohols; one alcohol with unusual behaviour moves the score by several percent yield, and five alcohols do not characterise generalisation to alcohols in general.
- The article gives the error of each validation alcohol only as a range (8-13 percent for three, about 20 percent for two) and publishes no predictions and no pooled value, so nothing of the article is reproduced exactly. The recorded re-run of its approach (a random forest on its 23 descriptors, scikit-learn instead of R) is this library's computation, not the authors' result.
- The data are taken from a compilation repository, not from the journal's supporting information, whose licence is not stated; the compilation's tables were checked against each other (descriptor rows, SMILES rows and yields agree for all 740 reactions) but not against the journal files.
- The yields are public; a candidate that embeds them, or settings tuned on these five alcohols, overfits. Treat scores as development scores.
- Candidates run in a separate process that never receives held-out values, but the process isolation is an audit-hook policy for honest program search, not a security boundary (ctypes stays available for scientific libraries); run adversarial evaluations in a container.
- The fingerprint random-forest seed scores 29.47 percent yield in 5 s on one thread (predicting the training mean scores 32.32); the re-run of the article's approach scores 16.78.
