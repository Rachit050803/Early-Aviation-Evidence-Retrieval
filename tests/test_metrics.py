"""Metric tests against hand-computed examples (ground rule 10)."""
import math

import pytest

from src.metrics import dcg, ndcg_at_k, precision_at_k

# One query. Judged labels: a=3, b=2, c=0, d=1, e=2.  Ranking: c, a, x (unjudged), b, d.
QRELS = {"a": 3, "b": 2, "c": 0, "d": 1, "e": 2}
RANKING = ["c", "a", "x", "b", "d"]


def test_dcg_by_hand() -> None:
    # gains 0,3,0,2,1 at ranks 1..5: 0/1 + 3/log2(3) + 0/2 + 2/log2(5) + 1/log2(6)
    #   = 0 + 1.892789 + 0 + 0.861353 + 0.386853 = 3.140995
    assert dcg([0, 3, 0, 2, 1]) == pytest.approx(3.140995, abs=1e-6)


def test_ndcg_by_hand() -> None:
    # ideal gains (all judged labels sorted, top 5): 3,2,2,1,0
    #   = 3/1 + 2/log2(3) + 2/2 + 1/log2(5) + 0 = 3 + 1.261860 + 1 + 0.430677 = 5.692536
    # nDCG@5 = 3.140995 / 5.692536 = 0.551775
    assert ndcg_at_k(RANKING, QRELS, 5) == pytest.approx(0.551775, abs=1e-6)


def test_ndcg_cutoff_and_perfect() -> None:
    # @2: DCG = 0 + 3/log2(3) = 1.892789; ideal = 3 + 2/log2(3) = 4.261860; ratio 0.444123
    assert ndcg_at_k(RANKING, QRELS, 2) == pytest.approx(0.444123, abs=1e-6)
    assert ndcg_at_k(["a", "b", "e", "d", "c"], QRELS, 5) == pytest.approx(1.0)


def test_ndcg_no_relevant() -> None:
    assert ndcg_at_k(["a"], {"a": 0}, 10) == 0.0


def test_precision_by_hand() -> None:
    # labels in top 5: 0,3,unjudged(0),2,1 -> label>=2: a, b -> 2/5
    assert precision_at_k(RANKING, QRELS, 5, 2) == pytest.approx(0.4)
    # P@10 still divides by 10 when the ranking is shorter
    assert precision_at_k(RANKING, QRELS, 10, 2) == pytest.approx(0.2)
    assert precision_at_k(RANKING, QRELS, 5, 1) == pytest.approx(0.6)


def test_log_base() -> None:
    assert 1 / math.log2(3) == pytest.approx(0.630930, abs=1e-6)
