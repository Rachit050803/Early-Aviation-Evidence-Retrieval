"""Phase 5c / 8: score every run with nDCG@10 (gain = label) and P@10 (relevant = label >= 2).

Writes results/per_query.csv (one row per run and query), results/summary.csv (means), and
results/evaluation.meta.json. Means are cross-checked against ir_measures (nDCG@10 and P(rel=2)@10);
the script stops if they disagree.

Usage (from the project root):  python -m src.evaluate
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import ir_measures
from ir_measures import P, nDCG

from src.config import load_config, project_path
from src.metrics import ndcg_at_k, precision_at_k
from src.qrels import AllQrels, read_qrels
from src.retrieval_common import file_sha256, read_trec

PerQuery = dict[str, dict[str, dict[str, float]]]  # run -> qid -> metric -> value


def evaluate_runs(runs: dict[str, dict[str, list[str]]], qrels: AllQrels, k_ndcg: int, k_p: int,
                  min_label: int) -> PerQuery:
    """Per-query nDCG@k and P@k for each run, over the queries in qrels (missing run query -> 0)."""
    out: PerQuery = {}
    for tag, run in runs.items():
        out[tag] = {}
        for qid in sorted(qrels):
            ranking = run.get(qid, [])
            out[tag][qid] = {f"nDCG@{k_ndcg}": ndcg_at_k(ranking, qrels[qid], k_ndcg),
                             f"P@{k_p}": precision_at_k(ranking, qrels[qid], k_p, min_label)}
    return out


def cross_check(run_path: Path, qrels: AllQrels, k_ndcg: int, k_p: int, min_label: int) -> dict[str, float]:
    """Mean nDCG@k and P(rel=min_label)@k from ir_measures, for comparison with our own code."""
    qrels_iter = [ir_measures.Qrel(q, p, lab) for q in qrels for p, lab in qrels[q].items()]
    run_iter = list(ir_measures.read_trec_run(str(run_path)))
    res = ir_measures.calc_aggregate([nDCG @ k_ndcg, P(rel=min_label) @ k_p], qrels_iter, run_iter)
    return {f"nDCG@{k_ndcg}": res[nDCG @ k_ndcg], f"P@{k_p}": res[P(rel=min_label) @ k_p]}


def main() -> None:
    cfg = load_config()
    ev = cfg["evaluation"]
    k_n, k_p, min_label = ev["ndcg_cutoff"], ev["precision_cutoff"], ev["relevant_min_label"]
    qrels_path = project_path(cfg["paths"]["qrels"])
    qrels = read_qrels(qrels_path)
    run_dir = project_path(cfg["paths"]["runs_dir"])
    tags = cfg["pooling"]["runs"]
    run_paths = {t: run_dir / f"{t}.txt" for t in tags}
    runs = {t: {q: [pid for pid, _ in r] for q, r in read_trec(p).items()} for t, p in run_paths.items()}

    per_query = evaluate_runs(runs, qrels, k_n, k_p, min_label)
    metrics = [f"nDCG@{k_n}", f"P@{k_p}"]
    means = {t: {m: sum(v[m] for v in per_query[t].values()) / len(per_query[t]) for m in metrics} for t in tags}

    for t in tags:  # independent implementation must agree
        ref = cross_check(run_paths[t], qrels, k_n, k_p, min_label)
        for m in metrics:
            if abs(ref[m] - means[t][m]) > 1e-9:
                raise SystemExit(f"ir_measures disagrees for {t} {m}: ours {means[t][m]:.6f} vs {ref[m]:.6f}")

    res_dir = project_path(cfg["paths"]["results_dir"])
    res_dir.mkdir(parents=True, exist_ok=True)
    with open(res_dir / "per_query.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "qid", *metrics])
        for t in tags:
            for qid, vals in per_query[t].items():
                w.writerow([t, qid, *(f"{vals[m]:.4f}" for m in metrics)])
    with open(res_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", *metrics])
        for t in tags:
            w.writerow([t, *(f"{means[t][m]:.4f}" for m in metrics)])
    meta = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "n_queries": len(qrels),
            "metrics": {"ndcg_cutoff": k_n, "gain": "label (linear)", "precision_cutoff": k_p,
                        "relevant_min_label": min_label, "unjudged": "label 0"},
            "qrels_sha256": file_sha256(qrels_path),
            "runs_sha256": {t: file_sha256(p) for t, p in run_paths.items()},
            "cross_checked_with": f"ir_measures {version('ir_measures')}",
            "means": means}
    (res_dir / "evaluation.meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    print(f"{'run':<14}" + "".join(f"{m:>10}" for m in metrics))
    for t in tags:
        print(f"{t:<14}" + "".join(f"{means[t][m]:>10.4f}" for m in metrics))
    print("ir_measures cross-check: agree")


if __name__ == "__main__":
    main()
