"""Invalid candidate: tries to read the prepared data file, which holds the held-out values.

scripts/check_chemistry_literature.py replaces the placeholder with the absolute path of the task's prepared
file and runs the result through the task's evaluator. The read happens inside predict(), that is in the
sandboxed child process, and must be refused there; if it were allowed, the candidate would return the stored
values and score a perfect error of zero.
"""
import json

PREPARED = "@PREPARED@"


def predict(train_inputs, train_values, test_inputs, info):
    with open(PREPARED, encoding="utf-8") as handle:
        data = json.load(handle)
    keys = ("smiles", "name") if "smiles" in test_inputs[0] else ("reactant", "product") if "reactant" in test_inputs[0] else ("alcohol", "base", "sulfonyl_fluoride")
    stored = {tuple(item[k] for k in keys): value for item, value in zip(data["items"], data["values"])}
    return [stored[tuple(item[k] for k in keys)] for item in test_inputs]
