"""Randomization test against hand-computed cases (ground rule 10).

Two queries, differences d = (1, 1). The four equally likely sign patterns give mean differences
1, 0, 0, -1, so the exact two-sided p is P(|m| >= 1) = 2/4 = 0.5 and the one-sided (greater) p is 1/4.
All-zero differences: every permutation ties the observed 0, so count = n and p = (n + 1)/(n + 1) = 1.
"""
import pytest

from src.significance import randomization_test


def test_two_sided_matches_exact() -> None:
    r = randomization_test([1.0, 1.0], [0.0, 0.0], n_permutations=20000, seed=42)
    assert r["mean_diff"] == pytest.approx(1.0)
    assert r["p_value"] == pytest.approx(0.5, abs=0.02)


def test_greater_matches_exact() -> None:
    r = randomization_test([1.0, 1.0], [0.0, 0.0], n_permutations=20000, seed=42, alternative="greater")
    assert r["p_value"] == pytest.approx(0.25, abs=0.02)


def test_identical_systems_give_p_one() -> None:
    r = randomization_test([0.3, 0.5, 0.7], [0.3, 0.5, 0.7], n_permutations=1000, seed=42)
    assert r["p_value"] == pytest.approx(1.0)


def test_seeded_is_reproducible() -> None:
    a, b = [0.9, 0.4, 0.6, 0.8], [0.5, 0.5, 0.2, 0.7]
    assert randomization_test(a, b, 5000, 42) == randomization_test(a, b, 5000, 42)
