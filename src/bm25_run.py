"""Phase 3: BM25 over the full collection, claim as query, source article excluded before the cutoff.

Usage (from the project root):
    python -m src.bm25_run

Reads data/passages.jsonl and queries/queries.jsonl; writes runs/bm25.txt (TREC) and runs/bm25.meta.json.
Settings come from config.yaml (retrieval.bm25, retrieval.run_depth). Deterministic: ties break by pid.
"""
from __future__ import annotations

import bm25s
import numpy as np
import Stemmer

from src.config import load_config, project_path
from src.retrieval_common import exclude_and_cut, file_sha256, load_jsonl, write_run_meta, write_trec


def tokenize(texts: list[str], stopwords: str, stemmer: Stemmer.Stemmer) -> list[list[str]]:
    """Lowercase, drop stopwords, stem; returns string tokens (same pipeline for passages and queries)."""
    return bm25s.tokenize(texts, stopwords=stopwords, stemmer=stemmer, return_ids=False, show_progress=False)


def main() -> None:
    """CLI entry point."""
    cfg = load_config()
    bc, depth = cfg["retrieval"]["bm25"], int(cfg["retrieval"]["run_depth"])
    passages = load_jsonl(project_path(cfg["paths"]["passages"]))
    queries = load_jsonl(project_path(cfg["paths"]["queries"]))
    pids = [p["pid"] for p in passages]
    pid_article = {p["pid"]: p["article"] for p in passages}

    stemmer = Stemmer.Stemmer(bc["stemmer"])
    retriever = bm25s.BM25(method=bc["method"], k1=float(bc["k1"]), b=float(bc["b"]))
    retriever.index(tokenize([p["text"] for p in passages], bc["stopwords"], stemmer), show_progress=False)

    q_tokens = tokenize([q["claim"] for q in queries], bc["stopwords"], stemmer)
    run = {}
    for q, toks in zip(queries, q_tokens):
        known = [t for t in toks if t in retriever.vocab_dict]
        scores = retriever.get_scores(known) if known else np.zeros(len(pids))
        run[q["qid"]] = exclude_and_cut(zip(pids, scores), pid_article, q["source_article"], depth)

    out = project_path(cfg["paths"]["runs_dir"]) / f"{bc['tag']}.txt"
    write_trec(out, run, bc["tag"])
    write_run_meta(out, bc["tag"], model="BM25 (bm25s)",
                   params={**bc, "run_depth": depth, "query_field": "claim", "index_field": "text",
                           "exclusion": "source article removed before cutoff"},
                   packages=["bm25s", "PyStemmer", "numpy"],
                   extra={"n_queries": len(run), "n_passages": len(passages),
                          "queries_sha256": file_sha256(project_path(cfg["paths"]["queries"]))})
    print(f"Wrote {out.relative_to(project_path('.'))}: {len(run)} queries x {depth} passages")


if __name__ == "__main__":
    main()
