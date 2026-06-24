import random

from richards.ml_sim import NeuralNet


def test_default_arch_trains_and_learns():
    random.seed(0)
    net = NeuralNet(layers=(2, 4, 1))
    first = net.train_xor(epochs=1)
    last = first
    for _ in range(500):
        last = net.train_xor(epochs=1)
    assert last < first


def test_deep_arch_does_not_crash():
    random.seed(1)
    NeuralNet(layers=(2, 8, 4, 1)).train_xor(epochs=3)
