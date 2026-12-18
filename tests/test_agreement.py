"""Weighted kappa against a hand-computed example (ground rule 10).

Main  = [0, 1, 2, 3], LLM = [0, 1, 3, 3]. Row marginals 1/4 each; column marginals (1/4, 1/4, 0, 1/2).
Observed weighted disagreement: one item off by 1 -> 1/4 (linear), 1/4 (quadratic).
Expected (linear):    1/4 * (1.75 + 1.25 + 1.25 + 1.25) = 1.375  -> kappa = 1 - 0.25/1.375 = 9/11
Expected (quadratic): 1/4 * (4.75 + 2.25 + 1.75 + 3.25) = 3.0    -> kappa = 1 - 0.25/3     = 11/12
Unweighted: p_o = 3/4, p_e = 1/16 + 1/16 + 0 + 1/8 = 1/4         -> kappa = (3/4 - 1/4)/(3/4) = 2/3
"""
import pytest

from src.agreement import weighted_kappa

MAIN = [0, 1, 2, 3]
LLM = [0, 1, 3, 3]


def test_linear() -> None:
    assert weighted_kappa(MAIN, LLM, "linear") == pytest.approx(9 / 11)


def test_quadratic() -> None:
    assert weighted_kappa(MAIN, LLM, "quadratic") == pytest.approx(11 / 12)


def test_unweighted() -> None:
    assert weighted_kappa(MAIN, LLM, None) == pytest.approx(2 / 3)


def test_perfect_agreement() -> None:
    assert weighted_kappa([0, 1, 2, 3, 3], [0, 1, 2, 3, 3], "linear") == pytest.approx(1.0)
