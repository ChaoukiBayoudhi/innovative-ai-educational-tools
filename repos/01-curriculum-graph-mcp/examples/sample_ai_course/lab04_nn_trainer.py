# @chapter: 4
# @role: lab
# @title: Lab 4 Neural Network Trainer
# @concept: sgd-trainer | SGD Trainer
# @requires: backpropagation, learning-rate
# @assesses: gradient-descent, backpropagation


def train_step(weights, grad, lr):
    return weights - lr * grad
