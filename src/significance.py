"""Phase 9: paired randomization (sign-flip) test on per-query nDCG@10, system_a vs system_b.

Under the null hypothesis the two systems are exchangeable per query, so each per-query difference keeps
or flips its sign with probability 1/2. The p-value is (count + 1) / (n + 1), where count is the number of
random sign assignments whose mean difference is at least as extreme as the observed one (two-sided: in
absolute value). Settings (systems, permutations, seed, sidedness) come from config.yaml.

Usage (from the project root, after python -m src.evaluate):  python -m src.significance
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone

import numpy as np

from src.config import load_config, project_path


def randomization_test(a: list[float], b: list[float], n_permutations: int, seed: int,
                       alternative: str = "two-sided") -> dict[str, float]:
    """Paired sign-flip test of mean(a - b). alternative: two-sided, greater (a > b) or less (a < b)."""
    if len(a) != len(b) or not a:
        raise ValueError("a and b must be non-empty and the same length")
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    observed = float(d.mean())
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_permutations, d.size))
    perm_means = (signs * d).mean(axis=1)
    eps = 1e-12  # guard against floating-point ties with the observed statistic
    if alternative == "two-sided":
        count = int(np.sum(np.abs(perm_means) >= abs(observed) - eps))
    elif alternative == "greater":
        count = int(np.sum(perm_means >= observed - eps))
    elif alternative == "less":
        count = int(np.sum(perm_means <= observed + eps))
    else:
        raise ValueError(f"unknown alternative: {alternative}")
    return {"mean_a": float(np.mean(a)), "mean_b": float(np.mean(b)), "mean_diff": observed,
            "count_as_extreme": count, "p_value": (count + 1) / (n_permutations + 1)}


def main() -> None:
    cfg = load_config()
    sig = cfg["significance"]
    metric = f"nDCG@{cfg['evaluation']['ndcg_cutoff']}"
    if sig["metric"] != metric:
        raise SystemExit(f"config significance.metric {sig['metric']} does not match {metric}")
    res_dir = project_path(cfg["paths"]["results_dir"])
    scores: dict[str, dict[str, float]] = {}
    with open(res_dir / "per_query.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            scores.setdefault(row["run"], {})[row["qid"]] = float(row[metric])
    a_name, b_name = sig["system_a"], sig["system_b"]
    qids = sorted(scores[a_name])
    a = [scores[a_name][q] for q in qids]
    b = [scores[b_name][q] for q in qids]
    result = randomization_test(a, b, sig["n_permutations"], sig["seed"], sig["alternative"])
    diffs = [x - y for x, y in zip(a, b)]
    out = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "metric": metric,
           "system_a": a_name, "system_b": b_name, "n_queries": len(qids),
           "n_permutations": sig["n_permutations"], "seed": sig["seed"], "alternative": sig["alternative"],
           "p_value_formula": "(count + 1) / (n_permutations + 1)", **result,
           "queries_a_better": sum(d > 0 for d in diffs), "queries_b_better": sum(d < 0 for d in diffs),
           "queries_tied": sum(d == 0 for d in diffs),
           "per_query_diff": {q: round(d, 4) for q, d in zip(qids, diffs)}}
    (res_dir / "significance.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"{a_name} mean {result['mean_a']:.4f} vs {b_name} mean {result['mean_b']:.4f}: "
          f"diff {result['mean_diff']:+.4f}, p = {result['p_value']:.4f} ({sig['alternative']}, "
          f"{sig['n_permutations']} permutations); {a_name} better on {out['queries_a_better']}, "
          f"{b_name} better on {out['queries_b_better']}, tied {out['queries_tied']}")


if __name__ == "__main__":
    main()
