"""Phase 1c: gather candidate articles (beyond the seeds) from seed outlinks and API search.

Usage (from the project root):
    python -m src.propose_candidates            # reuses cached API responses in data/raw/candidates/
    python -m src.propose_candidates --refresh  # re-query Wikipedia

Outputs:
    data/articles_candidates_stats.tsv (+ .meta.json): one row per shortlisted title with the number of
        seed articles linking to it, search hits, word count of the plain-text extract, and its lead text.
    data/raw/candidates/: cached raw API responses (links, search, info, extracts).
This script only ranks titles. The human-readable proposal with reasons is data/articles_candidates.md,
and the final list is chosen by Rachit (data/articles_final.txt).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import re
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any, Callable

from src.config import load_config, project_path
from src.wiki_api import WikiClient

YEAR_LIKE = re.compile(r"^(\d{1,4}s?|\d{1,4} in .+|.* \d{4}s?|(January|February|March|April|May|June|July|August|"
                       r"September|October|November|December) \d{1,2})$")
BROAD_PREFIXES = ("List of ", "Timeline of ", "History of ", "Index of ", "Outline of ")


def cached(raw_dir: Path, key: str, refresh: bool, fetch: Callable[[], Any]) -> Any:
    """Return the cached JSON for `key`, or call `fetch`, store the result with a timestamp, and return it."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", key)[:60] + "_" + hashlib.sha1(key.encode()).hexdigest()[:8] + ".json"
    path = raw_dir / name
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))["response"]
    data = fetch()
    rec = {"key": key, "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "response": data}
    path.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return data


def get_all(client: WikiClient, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Follow API `continue` tokens and return every response page."""
    out, cont = [], {}
    while True:
        data = client.get({**params, **cont})
        out.append(data)
        if "continue" not in data:
            return out
        cont = data["continue"]


def seed_pages(path: Path) -> list[str]:
    """Unique canonical titles from seeds_resolved.tsv (duplicates dropped)."""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    titles: list[str] = []
    for r in rows:
        if r["canonical_title"] and r["canonical_title"] not in titles:
            titles.append(r["canonical_title"])
    return titles


def outlinks(client: WikiClient, raw: Path, refresh: bool, title: str) -> list[str]:
    """Main-namespace links from one article."""
    pages = cached(raw, f"links {title}", refresh, lambda: get_all(
        client, {"action": "query", "titles": title, "prop": "links", "plnamespace": 0, "pllimit": "max"}))
    return [l["title"] for d in pages for p in d["query"]["pages"] for l in p.get("links", [])]


def search(client: WikiClient, raw: Path, refresh: bool, q: str, limit: int) -> list[str]:
    """Titles returned by full-text search for `q`."""
    data = cached(raw, f"search {q}", refresh, lambda: client.get(
        {"action": "query", "list": "search", "srsearch": q, "srlimit": limit, "srnamespace": 0}))
    return [r["title"] for r in data["query"]["search"]]


def page_info(client: WikiClient, raw: Path, refresh: bool, titles: list[str]) -> dict[str, dict[str, Any]]:
    """Resolve titles (following redirects) to page info; keyed by the requested title."""
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(titles), 50):
        batch = titles[i : i + 50]
        data = cached(raw, "info " + "|".join(batch), refresh, lambda: client.get(
            {"action": "query", "titles": "|".join(batch), "redirects": 1, "prop": "info|pageprops",
             "ppprop": "disambiguation"}))
        q = data["query"]
        hop = {n["from"]: n["to"] for n in q.get("normalized", [])}
        hop.update({r["from"]: r["to"] for r in q.get("redirects", [])})
        pages = {p["title"]: p for p in q["pages"]}
        for t in batch:
            cur, seen = t, set()
            while cur in hop and cur not in seen:
                seen.add(cur)
                cur = hop[cur]
            out[t] = pages.get(cur, {"missing": True})
    return out


def extract(client: WikiClient, raw: Path, refresh: bool, title: str) -> str:
    """Full plain-text extract of one article (used for word count and lead text)."""
    data = cached(raw, f"extract {title}", refresh, lambda: client.get(
        {"action": "query", "titles": title, "prop": "extracts", "explaintext": 1, "exsectionformat": "wiki"}))
    pages = data["query"]["pages"]
    return pages[0].get("extract", "") if pages else ""


def lead_text(text: str, max_chars: int = 600) -> str:
    """Text before the first section heading, flattened to one line and truncated."""
    lead = re.split(r"\n==", text, maxsplit=1)[0]
    lead = " ".join(lead.split())
    return lead if len(lead) <= max_chars else lead[:max_chars].rsplit(" ", 1)[0] + " ..."


def is_broad(title: str) -> bool:
    """Heuristic filter for dates, years, lists and history overviews (not candidates)."""
    return bool(YEAR_LIKE.match(title)) or title.startswith(BROAD_PREFIXES)


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true", help="ignore cached responses and re-query the API")
    args = ap.parse_args()

    cfg = load_config()
    cc = cfg["candidates"]
    raw = project_path(cc["raw_dir"])
    client = WikiClient.from_config(cfg)
    seeds = seed_pages(project_path(cfg["paths"]["seeds_resolved"]))
    seed_set = set(seeds)

    linked_from: dict[str, set[str]] = defaultdict(set)
    for s in seeds:
        for t in outlinks(client, raw, args.refresh, s):
            linked_from[t].add(s)
    search_hits: dict[str, list[str]] = defaultdict(list)
    for q in cc["search_queries"]:
        for t in search(client, raw, args.refresh, q, int(cc["search_limit"])):
            search_hits[t].append(q)

    pool = {t for t, s in linked_from.items() if len(s) >= int(cc["min_seed_links"])} | set(search_hits)
    pool = sorted(t for t in pool if t not in seed_set and not is_broad(t))
    info = page_info(client, raw, args.refresh, pool)

    by_page: dict[str, dict[str, Any]] = {}
    for t in pool:
        p = info[t]
        if p.get("missing") or p.get("invalid") or "disambiguation" in p.get("pageprops", {}):
            continue
        canon = p["title"]
        if canon in seed_set or is_broad(canon):
            continue
        row = by_page.setdefault(canon, {"title": canon, "pageid": p["pageid"], "revid": p.get("lastrevid", ""),
                                         "length_bytes": p.get("length", 0), "linked_from": set(), "search": set()})
        row["linked_from"] |= linked_from.get(t, set())
        row["search"] |= set(search_hits.get(t, []))

    rows = sorted(by_page.values(), key=lambda r: (-(len(r["linked_from"]) + 2 * len(r["search"])), r["title"]))
    rows = rows[: int(cc["max_shortlist"])]
    for r in rows:
        text = extract(client, raw, args.refresh, r["title"])
        r["n_words"] = len(text.split())
        r["lead"] = lead_text(text)

    out = project_path(cc["stats_tsv"])
    cols = ["title", "pageid", "revid", "length_bytes", "n_words", "n_seed_links", "n_search_hits",
            "linked_from", "search_queries", "lead"]
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r["title"], r["pageid"], r["revid"], r["length_bytes"], r["n_words"], len(r["linked_from"]),
                        len(r["search"]), "; ".join(sorted(r["linked_from"])), "; ".join(sorted(r["search"])),
                        r["lead"]])
    meta = {
        "script": "src.propose_candidates",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "user_agent": cfg["wikipedia"]["user_agent"],
        "params": cc,
        "n_seed_pages": len(seeds),
        "n_pool_before_filter": len(pool),
        "n_shortlisted": len(rows),
        "api_requests_this_run": client.n_requests,
        "score": "n_seed_links + 2 * n_search_hits",
        "python": platform.python_version(),
        "packages": {"requests": version("requests"), "pyyaml": version("pyyaml")},
    }
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(seeds)} seed pages, {len(pool)} pooled titles, {len(rows)} shortlisted; "
          f"{client.n_requests} API requests this run. Wrote {out.name}")


if __name__ == "__main__":
    main()
