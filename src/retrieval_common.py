"""Shared retrieval helpers: load passages and queries, apply source-article exclusion, write TREC runs and meta."""
from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any, Iterable

Ranking = list[tuple[str, float]]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a JSON-lines file."""
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def exclude_and_cut(scored: Iterable[tuple[str, float]], pid_article: dict[str, str], source_article: str,
                    depth: int) -> Ranking:
    """Drop passages from the query's source article, THEN sort (score desc, pid asc) and keep the top `depth`.

    Exclusion happens before the cutoff, so every query keeps `depth` passages from other articles.
    """
    kept = [(pid, float(s)) for pid, s in scored if pid_article[pid] != source_article]
    kept.sort(key=lambda x: (-x[1], x[0]))
    return kept[:depth]


def write_trec(path: Path, run: dict[str, Ranking], tag: str) -> None:
    """Write a TREC run file: 'qid Q0 pid rank score tag', ranks starting at 1."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for qid in sorted(run):
            for rank, (pid, score) in enumerate(run[qid], start=1):
                f.write(f"{qid} Q0 {pid} {rank} {score:.6f} {tag}\n")


def read_trec(path: Path) -> dict[str, Ranking]:
    """Read a TREC run file into qid -> [(pid, score)] in rank order."""
    run: dict[str, list[tuple[int, str, float]]] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            qid, _, pid, rank, score, _tag = line.split()
            run.setdefault(qid, []).append((int(rank), pid, float(score)))
    return {q: [(pid, s) for _, pid, s in sorted(rows)] for q, rows in run.items()}


def file_sha256(path: Path) -> str:
    """SHA-256 of a file, recorded in run metadata so runs can be tied to the exact queries/passages used."""
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def hf_model_revision(model_name: str) -> str | None:
    """Commit hash of a model in the local Hugging Face cache (refs/main), or None if not found."""
    from huggingface_hub import constants

    ref = Path(constants.HF_HUB_CACHE) / f"models--{model_name.replace('/', '--')}" / "refs" / "main"
    return ref.read_text().strip() if ref.exists() else None


def write_run_meta(run_path: Path, tag: str, model: str, params: dict[str, Any], packages: list[str],
                   extra: dict[str, Any] | None = None) -> None:
    """Write <tag>.meta.json next to the run file (ground rule 8)."""
    meta = {
        "tag": tag,
        "run_file": run_path.name,
        "model": model,
        "params": params,
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "packages": {p: version(p) for p in packages},
        **(extra or {}),
    }
    run_path.with_name(f"{tag}.meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
                                                      encoding="utf-8")
