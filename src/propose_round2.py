"""Phase 1c round 2: more candidates after the article cap was raised to 120 (Rachit, 2026-12-08).

Usage (from the project root):
    python -m src.propose_round2            # reuses cached API responses in data/raw/candidates/
    python -m src.propose_round2 --refresh

Link sources are the seeds plus the round-1 picks (config candidates.round2.link_sources). Titles that were
already seeds or already reviewed in round 1 are excluded. Writes candidates.round2.stats_tsv (+ .meta.json).
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from src.config import load_config, project_path
from src.propose_candidates import extract, is_broad, lead_text, outlinks, page_info, search, seed_pages
from src.wiki_api import WikiClient


def read_titles(path: Path) -> list[str]:
    """Non-comment, non-blank lines of a title list."""
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    cc, r2 = cfg["candidates"], cfg["candidates"]["round2"]
    raw = project_path(cc["raw_dir"])
    client = WikiClient.from_config(cfg)

    seeds = seed_pages(project_path(cfg["paths"]["seeds_resolved"]))
    picks = read_titles(project_path(r2["link_sources"]))
    sources = seeds + [p for p in picks if p not in seeds]
    excluded = set(seeds) | set(picks)
    for f in r2["exclude"]:
        excluded |= set(read_titles(project_path(f)))

    linked_from: dict[str, set[str]] = defaultdict(set)
    for s in sources:
        for t in outlinks(client, raw, args.refresh, s):
            linked_from[t].add(s)
    hits: dict[str, list[str]] = defaultdict(list)
    for q in r2["search_queries"]:
        for t in search(client, raw, args.refresh, q, int(cc["search_limit"])):
            hits[t].append(q)

    pool = {t for t, s in linked_from.items() if len(s) >= int(r2["min_links"])} | set(hits)
    pool = sorted(t for t in pool if t not in excluded and not is_broad(t))
    info = page_info(client, raw, args.refresh, pool)
    rows: dict[str, dict] = {}
    for t in pool:
        p = info[t]
        if p.get("missing") or p.get("invalid") or "disambiguation" in p.get("pageprops", {}):
            continue
        canon = p["title"]
        if canon in excluded or is_broad(canon):
            continue
        r = rows.setdefault(canon, {"title": canon, "pageid": p["pageid"], "length_bytes": p.get("length", 0),
                                    "linked_from": set(), "search": set()})
        r["linked_from"] |= linked_from.get(t, set())
        r["search"] |= set(hits.get(t, []))
    ranked = sorted(rows.values(), key=lambda r: (-(len(r["linked_from"]) + 2 * len(r["search"])), r["title"]))
    ranked = ranked[: int(r2["max_shortlist"])]
    for r in ranked:
        text = extract(client, raw, args.refresh, r["title"])
        r["n_words"], r["lead"] = len(text.split()), lead_text(text)

    out = project_path(r2["stats_tsv"])
    cols = ["title", "pageid", "length_bytes", "n_words", "n_links", "n_search_hits", "linked_from", "search", "lead"]
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in ranked:
            w.writerow([r["title"], r["pageid"], r["length_bytes"], r["n_words"], len(r["linked_from"]),
                        len(r["search"]), "; ".join(sorted(r["linked_from"])), "; ".join(sorted(r["search"])), r["lead"]])
    meta = {"script": "src.propose_round2", "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "params": r2, "n_sources": len(sources), "n_pool": len(pool), "n_shortlisted": len(ranked),
            "api_requests_this_run": client.n_requests, "score": "n_links + 2 * n_search_hits",
            "python": platform.python_version(), "packages": {"requests": version("requests")}}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(sources)} sources, {len(pool)} pooled, {len(ranked)} shortlisted; {client.n_requests} API requests")


if __name__ == "__main__":
    main()
