"""Unit tests for the training-data generator."""
from src.training_data import build_dataset


def test_dataset_has_both_classes_and_11_features():
    X, y = build_dataset(n_groups=60, seed=1)
    assert set(y) == {0, 1} and all(len(row) == 11 for row in X) and len(X) == len(y)


def test_same_seed_gives_same_data():
    assert build_dataset(30, seed=5) == build_dataset(30, seed=5)
