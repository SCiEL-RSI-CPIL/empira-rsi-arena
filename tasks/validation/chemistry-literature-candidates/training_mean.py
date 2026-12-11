"""Control candidate: predicts the mean of the training values. Its score must equal the evaluator's reported
training-mean error exactly."""


def predict(train_inputs, train_values, test_inputs, info):
    return [sum(train_values) / len(train_values)] * len(test_inputs)
