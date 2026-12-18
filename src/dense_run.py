"""Phase 6: dense (bi-encoder) retrieval over the full collection, claim as query, source article excluded.

Usage (from the project root):
    python -m src.dense_run --run dense_minilm
    python -m src.dense_run --run dense_bge

Encodes all passages once (cached in data/emb/<tag>.npy, git-ignored, keyed by model and passage-file hash),
scores by cosine similarity (normalized embeddings, dot product), removes the source article, keeps the top
`run_depth`, and writes runs/<tag>.txt (TREC) and runs/<tag>.meta.json. Settings: config.yaml retrieval.<run>.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from src.config import load_config, project_path
from src.retrieval_common import (exclude_and_cut, file_sha256, hf_model_revision, load_jsonl, write_run_meta,
                                  write_trec)


def passage_embeddings(model: SentenceTransformer, texts: list[str], cache: Path, key: dict[str, str],
                       batch_size: int, normalize: bool) -> np.ndarray:
    """Return passage embeddings, reusing the cache when model and passage file are unchanged."""
    key_file = cache.with_suffix(".key.json")
    if cache.exists() and key_file.exists() and json.loads(key_file.read_text()) == key:
        return np.load(cache)
    emb = model.encode(texts, batch_size=batch_size, normalize_embeddings=normalize, show_progress_bar=False,
                       convert_to_numpy=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache, emb)
    key_file.write_text(json.dumps(key, indent=2))
    return emb


def n_truncated(model: SentenceTransformer, texts: list[str]) -> int:
    """How many texts exceed the model's max_seq_length in tokens (their tails are ignored by the model)."""
    tok = model.tokenizer
    return sum(len(tok(t, add_special_tokens=True)["input_ids"]) > model.max_seq_length for t in texts)


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, choices=["dense_minilm", "dense_bge"])
    args = ap.parse_args()
    cfg = load_config()
    rc, depth = cfg["retrieval"][args.run], int(cfg["retrieval"]["run_depth"])
    torch.manual_seed(int(cfg["seed"]))

    p_path, q_path = project_path(cfg["paths"]["passages"]), project_path(cfg["paths"]["queries"])
    passages, queries = load_jsonl(p_path), load_jsonl(q_path)
    pids = [p["pid"] for p in passages]
    pid_article = {p["pid"]: p["article"] for p in passages}
    texts = [p["text"] for p in passages]

    model = SentenceTransformer(rc["model"], device=cfg["device"])
    revision = hf_model_revision(rc["model"])
    key = {"model": rc["model"], "revision": str(revision), "passages_sha256": file_sha256(p_path),
           "normalize": str(rc["normalize"])}
    emb = passage_embeddings(model, texts, project_path(cfg["paths"]["emb_dir"]) / f"{rc['tag']}.npy", key,
                             int(rc["batch_size"]), bool(rc["normalize"]))
    q_texts = [rc["query_prefix"] + q["claim"] for q in queries]
    q_emb = model.encode(q_texts, batch_size=int(rc["batch_size"]), normalize_embeddings=bool(rc["normalize"]),
                         show_progress_bar=False, convert_to_numpy=True)

    sims = q_emb @ emb.T
    run = {q["qid"]: exclude_and_cut(zip(pids, sims[i]), pid_article, q["source_article"], depth)
           for i, q in enumerate(queries)}

    out = project_path(cfg["paths"]["runs_dir"]) / f"{rc['tag']}.txt"
    write_trec(out, run, rc["tag"])
    write_run_meta(out, rc["tag"], model=rc["model"],
                   params={**rc, "run_depth": depth, "device": cfg["device"], "seed": cfg["seed"],
                           "similarity": "cosine (dot product of normalized embeddings)",
                           "query_field": "claim", "passage_prefix": "",
                           "exclusion": "source article removed before cutoff"},
                   packages=["sentence-transformers", "transformers", "torch", "numpy"],
                   extra={"model_revision": revision, "max_seq_length": model.max_seq_length,
                          "embedding_dim": int(emb.shape[1]), "n_passages_truncated": n_truncated(model, texts),
                          "queries_sha256": file_sha256(q_path), "passages_sha256": key["passages_sha256"],
                          "n_queries": len(run)})
    print(f"Wrote {out.relative_to(project_path('.'))}: {len(run)} queries x {depth} passages "
          f"(revision {revision}, dim {emb.shape[1]}, max_seq_length {model.max_seq_length})")


if __name__ == "__main__":
    main()
