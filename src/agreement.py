"""Phase 8: weighted Cohen's kappa between the main labels (qrels) and the LLM labels on the sampled pairs.

kappa_w = 1 - sum(w_ij * O_ij) / sum(w_ij * E_ij), with O the observed confusion proportions, E the
product of the two raters' marginals, and disagreement weights w_ij = |i - j| (linear) or (i - j)^2
(quadratic) over the label scale 0..3. The configured weighting (llm_judge.kappa_weights) is primary;
both are reported, plus unweighted kappa and raw agreement. Cross-checked against scikit-learn.

Usage (from the project root, after python -m src.llm_judge --import ...):  python -m src.agreement
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
from sklearn.metrics import cohen_kappa_score

from src.config import load_config, project_path
from src.judge import latest_judgments

LABELS = [0, 1, 2, 3]


def weighted_kappa(r1: list[int], r2: list[int], weights: str | None = "linear",
                   labels: list[int] = LABELS) -> float:
    """Cohen's kappa with linear, quadratic or no (None) disagreement weights."""
    if len(r1) != len(r2) or not r1:
        raise ValueError("ratings must be non-empty and the same length")
    idx = {lab: i for i, lab in enumerate(labels)}
    k = len(labels)
    obs = np.zeros((k, k))
    for x, y in zip(r1, r2):
        obs[idx[x], idx[y]] += 1
    obs /= obs.sum()
    exp = np.outer(obs.sum(axis=1), obs.sum(axis=0))
    i, j = np.indices((k, k))
    if weights == "linear":
        w = np.abs(i - j).astype(float)
    elif weights == "quadratic":
        w = ((i - j) ** 2).astype(float)
    elif weights is None:
        w = (i != j).astype(float)
    else:
        raise ValueError(f"unknown weights: {weights}")
    denom = float((w * exp).sum())
    return 1.0 if denom == 0 else 1.0 - float((w * obs).sum()) / denom


def main() -> None:
    cfg = load_config()
    main_labels = latest_judgments(project_path(cfg["paths"]["judgments"]))
    llm_labels = latest_judgments(project_path(cfg["paths"]["llm_judgments"]))
    pairs = sorted(p for p in llm_labels if p in main_labels)
    if not pairs:
        raise SystemExit("no LLM labels yet: run python -m src.llm_judge first")
    a = [int(main_labels[p]["label"]) for p in pairs]
    b = [int(llm_labels[p]["label"]) for p in pairs]

    result = {w or "unweighted": weighted_kappa(a, b, w) for w in ("linear", "quadratic", None)}
    for w, sk in (("linear", "linear"), ("quadratic", "quadratic"), (None, None)):
        ref = cohen_kappa_score(a, b, labels=LABELS, weights=sk)
        if abs(ref - result[w or "unweighted"]) > 1e-9:
            raise SystemExit(f"scikit-learn disagrees for {w}: {ref} vs {result[w or 'unweighted']}")

    confusion = [[sum(1 for x, y in zip(a, b) if x == i and y == j) for j in LABELS] for i in LABELS]
    models = sorted({str(llm_labels[p].get("model", "?")) for p in pairs})
    out = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "n_pairs": len(pairs),
           "primary_weights": cfg["llm_judge"]["kappa_weights"], "kappa": result,
           "exact_agreement": sum(x == y for x, y in zip(a, b)) / len(a),
           "within_one": sum(abs(x - y) <= 1 for x, y in zip(a, b)) / len(a),
           "binary_relevant_agreement": sum((x >= 2) == (y >= 2) for x, y in zip(a, b)) / len(a),
           "confusion_rows_main_cols_llm": confusion, "llm_models": models,
           "mean_label_main": float(np.mean(a)), "mean_label_llm": float(np.mean(b)),
           "cross_checked_with": "sklearn.metrics.cohen_kappa_score"}
    res_dir = project_path(cfg["paths"]["results_dir"])
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "agreement.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"{len(pairs)} pairs; kappa linear {result['linear']:.3f}, quadratic {result['quadratic']:.3f}, "
          f"unweighted {result['unweighted']:.3f}; exact agreement {out['exact_agreement']:.3f}")
    print("confusion (rows = main labels 0-3, cols = LLM labels 0-3):")
    for lab, row in zip(LABELS, confusion):
        print(f"  {lab}: {row}")


if __name__ == "__main__":
    main()
