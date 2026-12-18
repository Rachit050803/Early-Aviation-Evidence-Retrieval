"""Phase 5c: evaluation metrics. nDCG@k with gain = label (linear), and P@k with relevant = label >= min_label.

Unjudged passages count as label 0. The ideal ranking for nDCG uses every judged label of the query.
"""
from __future__ import annotations

import math

Qrels = dict[str, int]  # pid -> label, for one query


def dcg(gains: list[int]) -> float:
    """Discounted cumulative gain: sum of gain_i / log2(i + 1), ranks starting at 1."""
    return sum(g / math.log2(i + 1) for i, g in enumerate(gains, start=1))


def ndcg_at_k(ranking: list[str], qrels: Qrels, k: int) -> float:
    """nDCG@k for one query; 0.0 when the query has no passage with a positive label."""
    ideal = dcg(sorted(qrels.values(), reverse=True)[:k])
    if ideal == 0:
        return 0.0
    return dcg([qrels.get(pid, 0) for pid in ranking[:k]]) / ideal


def precision_at_k(ranking: list[str], qrels: Qrels, k: int, min_label: int) -> float:
    """Fraction of the top k (always divided by k) whose label is >= min_label."""
    return sum(qrels.get(pid, 0) >= min_label for pid in ranking[:k]) / k
