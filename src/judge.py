"""Phase 5b: blind judging tool. Appends labels to qrels/judgments.jsonl (append-only, latest record wins).

The tool never shows which system retrieved a passage, its rank, its score, or how many systems found it
(ground rule 7): it reads only pool.tsv (pids sorted alphabetically) and shuffles each query's pids with a seed.

Usage (from the project root):
  python -m src.judge                      # interactive: judge unjudged pairs one by one
  python -m src.judge --status             # progress per query
  python -m src.judge --export PATH        # write a blind judging packet (markdown) of unjudged pairs
  python -m src.judge --import PATH --note "..."   # append labels from a TSV: qid<TAB>pid<TAB>label[<TAB>note]
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import load_config, project_path
from src.pool import Pool, read_pool
from src.retrieval_common import load_jsonl

Pair = tuple[str, str]


def judging_order(pool: Pool, seed: int) -> list[Pair]:
    """Queries in qid order; within a query, pids in a seeded shuffle (independent of any system's ranking)."""
    order: list[Pair] = []
    for qid in sorted(pool):
        pids = sorted(pool[qid])
        random.Random(f"{seed}-{qid}").shuffle(pids)
        order.extend((qid, pid) for pid in pids)
    return order


def latest_judgments(path: Path) -> dict[Pair, dict[str, Any]]:
    """Latest record per (qid, pid); later lines win."""
    latest: dict[Pair, dict[str, Any]] = {}
    if path.exists():
        for rec in load_jsonl(path):
            latest[(rec["qid"], rec["pid"])] = rec
    return latest


def append_judgment(path: Path, qid: str, pid: str, label: int, note: str = "") -> None:
    """Append one judgment record; never rewrites the file (ground rule 6)."""
    if label not in (0, 1, 2, 3):
        raise ValueError(f"label must be 0-3, got {label}")
    rec = {"qid": qid, "pid": pid, "label": label, "note": note,
           "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def render_item(q: dict[str, Any], p: dict[str, Any], labels: dict[int, str]) -> str:
    """Text shown to the judge: claim, narrative, grade scale and the passage (no system information)."""
    scale = "\n".join(f"  {k} = {v}" for k, v in sorted(labels.items(), reverse=True))
    return (f"[{q['qid']}] CLAIM: {q['claim']}\n\nNARRATIVE: {q['narrative']}\n\nSCALE:\n{scale}\n\n"
            f"PASSAGE {p['pid']}  ({p['article']} > {p['section']})\n{p['text']}\n")


def _load(cfg: dict[str, Any]) -> tuple[Pool, dict[str, dict], dict[str, dict], Path]:
    pool = read_pool(project_path(cfg["paths"]["pool_dir"]) / "pool.tsv")
    queries = {q["qid"]: q for q in load_jsonl(project_path(cfg["paths"]["queries"]))}
    passages = {p["pid"]: p for p in load_jsonl(project_path(cfg["paths"]["passages"]))}
    return pool, queries, passages, project_path(cfg["paths"]["judgments"])


def export_packet(out: Path, cfg: dict[str, Any]) -> int:
    """Write unjudged pairs as a markdown packet, grouped by query, in the blind judging order."""
    pool, queries, passages, jpath = _load(cfg)
    done = latest_judgments(jpath)
    labels = {int(k): v for k, v in cfg["judging"]["labels"].items()}
    todo = [pr for pr in judging_order(pool, cfg["judging"]["shuffle_seed"]) if pr not in done]
    lines, cur = [], None
    scale = "\n".join(f"- {k} = {v}" for k, v in sorted(labels.items(), reverse=True))
    for qid, pid in todo:
        if qid != cur:
            q = queries[qid]
            lines += [f"\n# {qid}\n", f"**Claim:** {q['claim']}\n", f"**Narrative:** {q['narrative']}\n", scale, ""]
            cur = qid
        p = passages[pid]
        lines += [f"## {qid} | {pid}", f"*{p['article']} > {p['section']}*", "", p["text"], ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(todo)


def import_labels(src: Path, note: str, cfg: dict[str, Any], overwrite: bool = False) -> int:
    """Append labels from a TSV (qid, pid, label[, note]); skips pairs already judged unless overwrite."""
    pool, _, _, jpath = _load(cfg)
    pooled = {(q, p) for q, ps in pool.items() for p in ps}
    done = latest_judgments(jpath)
    n = 0
    for line in src.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("qid\t"):
            continue
        parts = line.split("\t")
        qid, pid, label = parts[0], parts[1], int(parts[2])
        if (qid, pid) not in pooled:
            raise ValueError(f"{qid} {pid} is not in the pool")
        if (qid, pid) in done and not overwrite:
            continue
        row_note = parts[3].strip() if len(parts) > 3 else ""
        append_judgment(jpath, qid, pid, label, "; ".join(x for x in (note, row_note) if x))
        n += 1
    return n


def status(cfg: dict[str, Any]) -> None:
    """Print judged / pooled counts per query."""
    pool, _, _, jpath = _load(cfg)
    done = latest_judgments(jpath)
    for qid, pids in pool.items():
        n = sum((qid, p) in done for p in pids)
        print(f"{qid}: {n}/{len(pids)}")
    print(f"total: {sum((q, p) in done for q, ps in pool.items() for p in ps)}/{sum(map(len, pool.values()))}")


def interactive(cfg: dict[str, Any]) -> None:
    """Judge unjudged pairs one at a time: 0-3 to label, s to skip, q to quit."""
    pool, queries, passages, jpath = _load(cfg)
    labels = {int(k): v for k, v in cfg["judging"]["labels"].items()}
    done = latest_judgments(jpath)
    todo = [pr for pr in judging_order(pool, cfg["judging"]["shuffle_seed"]) if pr not in done]
    for i, (qid, pid) in enumerate(todo, 1):
        print("\n" + "=" * 80 + f"\n{i}/{len(todo)} unjudged\n")
        print(render_item(queries[qid], passages[pid], labels))
        while True:
            ans = input("label 0-3, s=skip, q=quit: ").strip().lower()
            if ans in ("q", "s") or ans in ("0", "1", "2", "3"):
                break
        if ans == "q":
            return
        if ans == "s":
            continue
        note = input("note (optional): ").strip()
        append_judgment(jpath, qid, pid, int(ans), note)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--export", type=Path)
    ap.add_argument("--import", dest="import_path", type=Path)
    ap.add_argument("--note", default="")
    ap.add_argument("--overwrite", action="store_true", help="append new labels even for judged pairs")
    a = ap.parse_args()
    cfg = load_config()
    if a.status:
        status(cfg)
    elif a.export:
        print(f"Exported {export_packet(a.export, cfg)} unjudged pairs to {a.export}")
    elif a.import_path:
        print(f"Appended {import_labels(a.import_path, a.note, cfg, a.overwrite)} judgments")
    else:
        interactive(cfg)


if __name__ == "__main__":
    main()
