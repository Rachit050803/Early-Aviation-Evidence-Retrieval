"""Phase 1c helper: word counts, estimated paragraph counts and lead text for seed and shortlisted titles.

Usage (from the project root):
    python -m src.candidate_report            # reuses cached extracts in data/raw/candidates/
    python -m src.candidate_report --refresh

Reads data/seeds_resolved.tsv and a shortlist (default data/candidates_shortlist.txt); writes a review TSV
(default data/candidates_review.tsv) plus .meta.json. Round 2:
    python -m src.candidate_report --shortlist data/candidates_shortlist_round2.txt \
        --out data/candidates_review_round2.tsv --no-seeds
The paragraph estimate drops the sections listed in config collection.drop_sections and counts non-empty
paragraphs. It is only an estimate: the Phase 1d merge rule is not known yet.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import re
from datetime import datetime, timezone
from importlib.metadata import version

from src.config import load_config, project_path
from src.propose_candidates import extract, lead_text, page_info, seed_pages
from src.wiki_api import WikiClient

HEADING = re.compile(r"^(=+)\s*(.*?)\s*=+\s*$")


def estimate_paragraphs(text: str, drop: set[str]) -> int:
    """Count non-empty paragraphs outside dropped sections (and their subsections)."""
    n, skip_level = 0, None
    for line in text.split("\n"):
        m = HEADING.match(line.strip())
        if m:
            level, name = len(m.group(1)), m.group(2).strip().lower()
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and name in drop:
                skip_level = level
            continue
        if skip_level is None and line.strip():
            n += 1
    return n


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--shortlist", default="data/candidates_shortlist.txt", help="root-relative title list")
    ap.add_argument("--out", default="data/candidates_review.tsv", help="root-relative output TSV")
    ap.add_argument("--no-seeds", action="store_true", help="do not include the seed articles")
    args = ap.parse_args()
    cfg = load_config()
    raw = project_path(cfg["candidates"]["raw_dir"])
    drop = {s.lower() for s in cfg["collection"]["drop_sections"]}
    client = WikiClient.from_config(cfg)

    seeds = seed_pages(project_path(cfg["paths"]["seeds_resolved"]))
    lines = project_path(args.shortlist).read_text(encoding="utf-8").splitlines()
    groups: list[tuple[str, str]] = []
    group = ""
    for ln in lines:
        if ln.startswith("# ") and not ln.startswith(("# Phase", "# SUGG")):
            group = ln[2:].strip()
        elif ln.strip() and not ln.startswith("#"):
            groups.append((ln.strip(), group))
    info = page_info(client, raw, args.refresh, [t for t, _ in groups])

    rows = []
    seed_rows = [] if args.no_seeds else [(s, "seed") for s in seeds]
    for title, kind in seed_rows + groups:
        p = info.get(title, {}) if kind != "seed" else {"title": title}
        canon = p.get("title", "")
        if not canon or p.get("missing"):
            rows.append({"title": title, "kind": kind, "canonical": "MISSING"})
            continue
        text = extract(client, raw, args.refresh, canon)
        rows.append({"title": title, "kind": kind, "canonical": canon, "pageid": p.get("pageid", ""),
                     "n_words": len(text.split()), "est_paragraphs": estimate_paragraphs(text, drop),
                     "disambiguation": "yes" if "disambiguation" in p.get("pageprops", {}) else "",
                     "lead": lead_text(text, 900)})
    out = project_path(args.out)
    cols = ["title", "kind", "canonical", "pageid", "n_words", "est_paragraphs", "disambiguation", "lead"]
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(rows)
    meta = {"script": "src.candidate_report", "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "n_rows": len(rows), "api_requests_this_run": client.n_requests,
            "note": "est_paragraphs counts non-empty extract paragraphs outside drop_sections; merge rule unknown",
            "python": platform.python_version(), "packages": {"requests": version("requests")}}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out.name}: {len(rows)} rows, {client.n_requests} API requests")


if __name__ == "__main__":
    main()
