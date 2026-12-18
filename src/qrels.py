"""Phase 5c: build qrels/qrels.txt (TREC "qid 0 pid label") from the latest judgment per (qid, pid).

Also checks that every pooled pair is judged and reports, per query, how many passages are graded >= 2.

qrels.txt is a derived file. Ground rule 6 forbids overwriting files in qrels/, so a re-run that would change
an existing qrels.txt first copies the old file to qrels/qrels.<timestamp>.bak.txt; an unchanged file is left alone.

Usage (from the project root):  python -m src.qrels
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from src.config import load_config, project_path
from src.judge import latest_judgments
from src.pool import read_pool

AllQrels = dict[str, dict[str, int]]  # qid -> pid -> label


def build_qrels(judgments_path: Path) -> AllQrels:
    """Latest label per (qid, pid), grouped by query."""
    qrels: AllQrels = {}
    for (qid, pid), rec in latest_judgments(judgments_path).items():
        qrels.setdefault(qid, {})[pid] = int(rec["label"])
    return qrels


def qrels_text(qrels: AllQrels) -> str:
    """TREC qrels text, sorted by qid then pid."""
    lines = [f"{qid} 0 {pid} {qrels[qid][pid]}" for qid in sorted(qrels) for pid in sorted(qrels[qid])]
    return "\n".join(lines) + "\n"


def read_qrels(path: Path) -> AllQrels:
    """Parse a TREC qrels file."""
    qrels: AllQrels = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            qid, _, pid, label = line.split()
            qrels.setdefault(qid, {})[pid] = int(label)
    return qrels


def write_qrels(path: Path, text: str) -> str:
    """Write qrels text; back up a differing existing file first. Returns what happened."""
    if path.exists():
        if path.read_text(encoding="utf-8") == text:
            return "unchanged"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = path.with_name(f"{path.stem}.{stamp}.bak{path.suffix}")
        shutil.copy2(path, backup)
        path.write_text(text, encoding="utf-8")
        return f"updated (old copy kept as {backup.name})"
    path.write_text(text, encoding="utf-8")
    return "written"


def main() -> None:
    cfg = load_config()
    min_label = cfg["evaluation"]["relevant_min_label"]
    pool = read_pool(project_path(cfg["paths"]["pool_dir"]) / "pool.tsv")
    qrels = build_qrels(project_path(cfg["paths"]["judgments"]))

    missing = [(q, p) for q in pool for p in pool[q] if p not in qrels.get(q, {})]
    status = write_qrels(project_path(cfg["paths"]["qrels"]), qrels_text(qrels))
    print(f"qrels.txt: {status}; {sum(map(len, qrels.values()))} judged pairs, {len(missing)} pooled pairs unjudged")

    summary = {}
    for qid in sorted(qrels):
        labels = list(qrels[qid].values())
        summary[qid] = {f"n_label_{g}": labels.count(g) for g in (3, 2, 1, 0)}
        summary[qid]["n_relevant"] = sum(x >= min_label for x in labels)
        flag = "  <-- fewer than 3 relevant" if summary[qid]["n_relevant"] < 3 else ""
        print(f"{qid}: " + " ".join(f"{g}:{labels.count(g)}" for g in (3, 2, 1, 0))
              + f"  relevant(>={min_label}): {summary[qid]['n_relevant']}{flag}")
    out = project_path(cfg["paths"]["results_dir"]) / "qrels_summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"relevant_min_label": min_label, "unjudged_pooled_pairs": missing,
                               "per_query": summary}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
