"""Invalid candidate: one prediction too few. The evaluator must reject it (valid false, no score)."""


def predict(train_inputs, train_values, test_inputs, info):
    return [0.0] * (len(test_inputs) - 1)
