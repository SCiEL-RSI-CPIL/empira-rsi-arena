"""Invalid candidate: a NaN among the predictions. The evaluator must reject it (valid false, no score)."""


def predict(train_inputs, train_values, test_inputs, info):
    values = [0.0] * len(test_inputs)
    values[0] = float("nan")
    return values
