"""Phase 5a: pool the top-k passages of every run, deduplicated per query -> pool/pool.tsv (+ pool.meta.json).

The pool only ever grows as runs are added; judgments are never discarded (they live in qrels/).
The pool file lists (qid, pid) pairs sorted by pid, so it says nothing about which system found a passage.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from src.config import load_config, project_path
from src.retrieval_common import Ranking, file_sha256, read_trec

Pool = dict[str, list[str]]


def build_pool(runs: dict[str, dict[str, Ranking]], depth: int) -> Pool:
    """Union of each run's top-`depth` pids per query, sorted by pid (no system or rank information kept)."""
    pool: dict[str, set[str]] = {}
    for run in runs.values():
        for qid, ranking in run.items():
            pool.setdefault(qid, set()).update(pid for pid, _ in ranking[:depth])
    return {qid: sorted(pids) for qid, pids in sorted(pool.items())}


def pool_growth(runs: dict[str, dict[str, Ranking]], depth: int) -> list[tuple[str, int]]:
    """Cumulative pool size after adding each run, in the given order."""
    out, acc = [], {}
    for tag, run in runs.items():
        out.append((tag, sum(len(v) for v in build_pool({**acc, tag: run}, depth).values())))
        acc[tag] = run
    return out


def read_pool(path: Path) -> Pool:
    """Read pool.tsv (qid<TAB>pid) into qid -> [pid]."""
    pool: Pool = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip() and not line.startswith("qid\t"):
                qid, pid = line.rstrip("\n").split("\t")
                pool.setdefault(qid, []).append(pid)
    return pool


def main() -> None:
    cfg = load_config()
    depth, tags = cfg["pooling"]["depth"], cfg["pooling"]["runs"]
    runs_dir = project_path(cfg["paths"]["runs_dir"])
    runs = {t: read_trec(runs_dir / f"{t}.txt") for t in tags}
    pool = build_pool(runs, depth)
    out = project_path(cfg["paths"]["pool_dir"]) / "pool.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("qid\tpid\n")
        for qid, pids in pool.items():
            f.writelines(f"{qid}\t{pid}\n" for pid in pids)
    meta = {
        "depth": depth,
        "runs": {t: file_sha256(runs_dir / f"{t}.txt") for t in tags},
        "n_pairs": sum(len(v) for v in pool.values()),
        "per_query": {q: len(v) for q, v in pool.items()},
        "growth": pool_growth(runs, depth),
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    out.with_name("pool.meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(project_path('.'))}: {meta['n_pairs']} pairs; growth {meta['growth']}")


if __name__ == "__main__":
    main()
