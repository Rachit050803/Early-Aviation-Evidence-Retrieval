"""Phases 4 and 7: rerank the BM25 top N with a cross-encoder (runs `ce` and `ce_narr`).

Usage (from the project root):
    python -m src.ce_rerank --run ce        # claim as the query (Phase 4)
    python -m src.ce_rerank --run ce_narr   # claim + narrative as the query (Phase 7)

Reads runs/bm25.txt (already source-excluded), takes its top `rerank_depth` per query, scores (query, passage)
pairs with the cross-encoder on CPU, and writes runs/<tag>.txt (TREC) and runs/<tag>.meta.json.
Settings come from config.yaml (retrieval.<run>). Ties break by pid.
"""
from __future__ import annotations

import argparse
from typing import Any

import torch
from sentence_transformers import CrossEncoder

from src.config import load_config, project_path
from src.retrieval_common import file_sha256, hf_model_revision, load_jsonl, read_trec, write_run_meta, write_trec


def query_text(q: dict[str, Any], field: str, template: str | None) -> str:
    """Build the cross-encoder query from the claim, or claim + narrative."""
    if field == "claim":
        return q["claim"]
    if field == "claim+narrative":
        return (template or "{claim} {narrative}").format(claim=q["claim"], narrative=q["narrative"])
    raise ValueError(f"unknown query_field {field!r}")


def rerank(model: CrossEncoder, query: str, cands: list[str], texts: dict[str, str],
           batch_size: int) -> list[tuple[str, float]]:
    """Score every candidate passage against the query; return (pid, score) sorted by score desc, pid asc."""
    scores = model.predict([(query, texts[pid]) for pid in cands], batch_size=batch_size, show_progress_bar=False)
    ranked = [(pid, float(s)) for pid, s in zip(cands, scores)]
    ranked.sort(key=lambda x: (-x[1], x[0]))
    return ranked


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, choices=["ce", "ce_narr"])
    args = ap.parse_args()
    cfg = load_config()
    rc = cfg["retrieval"][args.run]
    depth = int(rc["rerank_depth"])
    torch.manual_seed(int(cfg["seed"]))
    torch.set_num_threads(max(1, torch.get_num_threads()))

    passages = {p["pid"]: p for p in load_jsonl(project_path(cfg["paths"]["passages"]))}
    texts = {pid: p["text"] for pid, p in passages.items()}
    queries = load_jsonl(project_path(cfg["paths"]["queries"]))
    runs_dir = project_path(cfg["paths"]["runs_dir"])
    first = read_trec(runs_dir / f"{rc['first_stage']}.txt")

    model = CrossEncoder(rc["model"], max_length=int(rc["max_length"]), device=cfg["device"])
    run, n_pairs_truncated = {}, 0
    for q in queries:
        cands = [pid for pid, _ in first[q["qid"]][:depth]]
        assert all(passages[pid]["article"] != q["source_article"] for pid in cands), "exclusion violated"
        qtext = query_text(q, rc["query_field"], rc.get("query_template"))
        n_pairs_truncated += sum(len(model.tokenizer(qtext, texts[pid])["input_ids"]) > int(rc["max_length"])
                                 for pid in cands)
        run[q["qid"]] = rerank(model, qtext, cands, texts, int(rc["batch_size"]))

    out = runs_dir / f"{rc['tag']}.txt"
    write_trec(out, run, rc["tag"])
    commit = hf_model_revision(rc["model"])
    write_run_meta(out, rc["tag"], model=rc["model"],
                   params={**rc, "device": cfg["device"], "seed": cfg["seed"],
                           "activation": type(model.activation_fn).__name__,
                           "exclusion": "inherited from the source-excluded BM25 run"},
                   packages=["sentence-transformers", "transformers", "torch"],
                   extra={"model_revision": commit, "first_stage_run": f"{rc['first_stage']}.txt",
                          "n_queries": len(run), "n_pairs_over_max_length": n_pairs_truncated,
                          "queries_sha256": file_sha256(project_path(cfg["paths"]["queries"]))})
    print(f"Wrote {out.relative_to(project_path('.'))}: {len(run)} queries x {depth} reranked passages "
          f"(model revision {commit})")


if __name__ == "__main__":
    main()
