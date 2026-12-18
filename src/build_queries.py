"""Phase 2: validate queries/queries_spec.yaml against data/passages.jsonl and write queries/queries.jsonl.

Usage (from the project root):
    python -m src.build_queries

Checks: 20 unique qids, each source_pid exists, each `verbatim` sentence occurs exactly in its source passage,
claims and narratives are non-empty, and every narrative states what earns a 3, a 2 and a 1.
Writes queries/queries.jsonl ({"qid", "claim", "source_article", "source_pid", "narrative"}) and
queries/queries.meta.json (provenance, per-query origin, any bracketed edits).
"""
from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

import yaml

from src.config import load_config, project_path

SPEC = "queries/queries_spec.yaml"


def load_passages(path: Path) -> dict[str, dict[str, Any]]:
    """pid -> passage record."""
    with open(path, encoding="utf-8") as f:
        return {p["pid"]: p for p in map(json.loads, f)}


def norm(text: str) -> str:
    """Collapse whitespace (passages join merged paragraphs with newlines)."""
    return " ".join(text.split())


def validate(spec: list[dict[str, Any]], passages: dict[str, dict[str, Any]], n_expected: int) -> list[str]:
    """Return a list of problems (empty if the spec is valid)."""
    problems = []
    qids = [q["qid"] for q in spec]
    if len(qids) != n_expected or len(set(qids)) != len(qids):
        problems.append(f"expected {n_expected} unique qids, got {len(set(qids))} unique of {len(qids)}")
    for q in spec:
        p = passages.get(q["source_pid"])
        if p is None:
            problems.append(f"{q['qid']}: source_pid {q['source_pid']} not in passages.jsonl")
            continue
        if norm(q["verbatim"]) not in norm(p["text"]):
            problems.append(f"{q['qid']}: verbatim sentence not found in {q['source_pid']}")
        narr = q.get("narrative", "")
        if not narr.strip() or not all(f"Grade {g}" in narr for g in (3, 2, 1)):
            problems.append(f"{q['qid']}: narrative must state Grade 3, Grade 2 and Grade 1")
    return problems


def main() -> None:
    """CLI entry point."""
    cfg = load_config()
    paths = cfg["paths"]
    spec = yaml.safe_load(project_path(SPEC).read_text(encoding="utf-8"))
    passages = load_passages(project_path(paths["passages"]))
    problems = validate(spec, passages, int(cfg["queries"]["n_queries"]))
    if problems:
        raise SystemExit("STOP: invalid query spec:\n  " + "\n  ".join(problems))

    out = project_path(paths["queries"])
    rows = []
    for q in spec:
        rows.append({"qid": q["qid"], "claim": norm(q.get("claim") or q["verbatim"]),
                     "source_article": passages[q["source_pid"]]["article"], "source_pid": q["source_pid"],
                     "narrative": norm(q["narrative"])})
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    meta = {
        "script": "src.build_queries",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "spec": SPEC,
        "provenance": ("2026-12-10: 20 claims picked and narratives written. "
                       "Q01-Q10 adapt the progress-report claims and narratives; Q11-Q20 are new."),
        "per_query": {q["qid"]: {"origin": q["origin"], "control": bool(q.get("control", False)),
                                 "bracketed_edit": bool(q.get("claim")), "verbatim": norm(q["verbatim"])}
                      for q in spec},
        "n_queries": len(rows),
        "source_articles": sorted({r["source_article"] for r in rows}),
        "python": platform.python_version(),
        "packages": {"pyyaml": version("pyyaml")},
    }
    out.with_name("queries.meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
    print(f"Wrote {len(rows)} queries to {out.relative_to(project_path('.'))} "
          f"({sum(1 for q in spec if q.get('claim'))} with bracketed edits)")


if __name__ == "__main__":
    main()
