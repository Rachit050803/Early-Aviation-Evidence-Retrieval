"""Phase 1d: fetch the final articles as plain text with section headings and split them into passages.

Usage (from the project root):
    python -m src.build_collection            # reuses cached API responses in data/raw/articles/
    python -m src.build_collection --refresh  # re-fetch (new revids)

Inputs:  data/articles_final.txt (Rachit's list), config.yaml (collection.*).
Outputs: data/articles.tsv, data/passages.jsonl, data/collection_stats.json (+ .meta.json for each output).
Stops with an error, without substituting, if a title is missing or redirects elsewhere.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import re
import statistics
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any
from urllib.parse import quote

from src.config import load_config, project_path
from src.wiki_api import WikiClient

HEADING = re.compile(r"^(=+)\s*(.*?)\s*=+\s*$")
LEAD = "Lead"


def read_titles(path: Path) -> list[str]:
    """Non-blank, non-comment lines of the final article list."""
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def slugify(title: str) -> str:
    """ASCII, lowercase, underscore slug used as the pid prefix (e.g. 'Ader Éole' -> 'ader_eole')."""
    base = "".join(c for c in unicodedata.normalize("NFKD", title) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", base.lower()).strip("_")


def wiki_url(title: str) -> str:
    """Canonical English Wikipedia URL for a title."""
    return "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"), safe="()_,'!-.:")


def is_dropped(name: str, drop: set[str]) -> bool:
    """True if a heading is a dropped section, or a combination of them ('Notes and references')."""
    parts = [p.strip() for p in re.split(r",|&|\band\b", name.lower()) if p.strip()]
    return bool(parts) and all(p in drop for p in parts)


def split_sections(text: str, drop: set[str]) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Split an extract into (section path, paragraphs) in order, skipping dropped sections and subsections.

    Returns the kept sections and the names of the dropped headings.
    """
    sections: list[tuple[str, list[str]]] = [(LEAD, [])]
    path: list[tuple[int, str]] = []
    skip_level: int | None = None
    dropped: list[str] = []
    for line in text.split("\n"):
        m = HEADING.match(line.strip())
        if m:
            level, name = len(m.group(1)), m.group(2).strip()
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is not None:
                continue
            if is_dropped(name, drop):
                skip_level = level
                dropped.append(name)
                continue
            path = [(lv, nm) for lv, nm in path if lv < level] + [(level, name)]
            sections.append((" > ".join(nm for _, nm in path), []))
            continue
        para = " ".join(line.split())
        if skip_level is None and para:
            sections[-1][1].append(para)
    return [(s, ps) for s, ps in sections if ps], dropped


def n_words(text: str) -> int:
    """Whitespace word count."""
    return len(text.split())


def merge_paragraphs(paras: list[str], min_words: int, min_keep: int) -> list[str]:
    """Merge paragraphs under `min_words` into the following one; a short tail joins the previous passage.

    Merged pieces are joined with a newline. A section whose total text is under `min_keep` words is dropped.
    """
    out: list[str] = []
    buf: list[str] = []
    for p in paras:
        buf.append(p)
        if n_words(" ".join(buf)) >= min_words:
            out.append("\n".join(buf))
            buf = []
    if buf:
        if out:
            out[-1] = out[-1] + "\n" + "\n".join(buf)
        elif n_words(" ".join(buf)) >= min_keep:
            out.append("\n".join(buf))
    return out


def fetch_article(client: WikiClient, raw_dir: Path, title: str, refresh: bool) -> dict[str, Any]:
    """Cached fetch of one article's plain-text extract (with headings), revision id and page info."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    cache = raw_dir / f"{slugify(title)}.json"
    if cache.exists() and not refresh:
        rec = json.loads(cache.read_text(encoding="utf-8"))
        if rec["title_requested"] == title:
            return rec
    params = {"action": "query", "titles": title, "redirects": 1, "prop": "extracts|revisions|info",
              "explaintext": 1, "exsectionformat": "wiki", "rvprop": "ids|timestamp"}
    rec = {"title_requested": title, "request": params,
           "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "response": client.get(params)}
    cache.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return rec


def page_of(rec: dict[str, Any]) -> dict[str, Any]:
    """The single page in a cached response; raises if it is missing or a redirect to another title."""
    q = rec["response"]["query"]
    page = q["pages"][0]
    if page.get("missing") or page.get("invalid"):
        raise SystemExit(f"STOP: '{rec['title_requested']}' does not exist on Wikipedia. Nothing was substituted.")
    if page["title"] != rec["title_requested"] or q.get("redirects"):
        raise SystemExit(f"STOP: '{rec['title_requested']}' now resolves to '{page['title']}'. Nothing was substituted.")
    return page


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true", help="ignore cached responses and re-fetch")
    args = ap.parse_args()
    cfg = load_config()
    col, paths = cfg["collection"], cfg["paths"]
    drop = {s.lower() for s in col["drop_sections"] + col.get("drop_sections_extra", [])}
    min_words, min_keep = int(col["merge_min_words"]), int(col["min_keep_words"])

    titles = read_titles(project_path(paths["articles_final"]))
    if len(set(titles)) != len(titles):
        raise SystemExit("STOP: duplicate titles in articles_final.txt")
    if not col["n_articles_min"] <= len(titles) <= col["n_articles_max"]:
        raise SystemExit(f"STOP: {len(titles)} articles is outside {col['n_articles_min']}-{col['n_articles_max']}")
    slugs = Counter(slugify(t) for t in titles)
    if any(n > 1 for n in slugs.values()):
        raise SystemExit(f"STOP: pid prefix collision: {[s for s, n in slugs.items() if n > 1]}")

    client = WikiClient.from_config(cfg)
    raw_dir = project_path(col["raw_articles_dir"])
    articles, passages = [], []
    dropped_names: Counter[str] = Counter()
    n_raw_paras = n_tiny_sections = 0
    for title in titles:
        rec = fetch_article(client, raw_dir, title, args.refresh)
        page = page_of(rec)
        rev = page["revisions"][0]
        articles.append({"title": title, "pageid": page["pageid"], "revid": rev["revid"], "url": wiki_url(title),
                         "fetch_date": rec["fetched_at"][:10], "rev_timestamp": rev["timestamp"]})
        sections, dropped = split_sections(page.get("extract", ""), drop)
        dropped_names.update(dropped)
        k = 0
        for section, paras in sections:
            n_raw_paras += len(paras)
            merged = merge_paragraphs(paras, min_words, min_keep)
            n_tiny_sections += not merged
            for text in merged:
                passages.append({"pid": f"{slugify(title)}_{k:04d}", "article": title, "pageid": page["pageid"],
                                 "revid": rev["revid"], "section": section, "text": text, "n_words": n_words(text)})
                k += 1

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    pkgs = {"requests": version("requests"), "pyyaml": version("pyyaml")}
    out_tsv = project_path(paths["articles_tsv"])
    with open(out_tsv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(articles[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(articles)
    out_p = project_path(paths["passages"])
    with open(out_p, "w", encoding="utf-8") as f:
        for p in passages:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    per_article = Counter(p["article"] for p in passages)
    lens = [p["n_words"] for p in passages]
    stats = {
        "n_articles": len(articles), "n_passages": len(passages), "n_raw_paragraphs": n_raw_paras,
        "n_short_sections_dropped": n_tiny_sections,
        "target_passage_range": [col["n_passages_min"], col["n_passages_max"]],
        "in_target_range": col["n_passages_min"] <= len(passages) <= col["n_passages_max"],
        "words_per_passage": {"mean": round(statistics.mean(lens), 1), "median": statistics.median(lens),
                              "min": min(lens), "max": max(lens), "total": sum(lens)},
        "n_passages_over_200_words": sum(x > 200 for x in lens),
        "n_passages_over_380_words": sum(x > 380 for x in lens),
        "passages_per_article": {"min": min(per_article.values()), "median": statistics.median(per_article.values()),
                                 "max": max(per_article.values())},
        "per_article": dict(sorted(per_article.items(), key=lambda kv: -kv[1])),
        "dropped_section_names": dict(dropped_names.most_common()),
        "merge_rule": {"merge_min_words": min_words, "min_keep_words": min_keep,
                       "rule": "short paragraphs merge into the following paragraph of the same section; "
                               "a short tail joins the previous passage"},
    }
    out_s = project_path(paths["collection_stats"])
    out_s.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    meta = {"script": "src.build_collection", "generated_at": now, "user_agent": cfg["wikipedia"]["user_agent"],
            "api_params": {k: v for k, v in rec["request"].items() if k != "titles"},
            "fetched_at": sorted({a["fetch_date"] for a in articles}), "collection_config": col,
            "api_requests_this_run": client.n_requests, "python": platform.python_version(), "packages": pkgs}
    for out in (out_tsv, out_p, out_s):
        out.with_name(out.stem + ".meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
                                                          encoding="utf-8")
    flag = "inside" if stats["in_target_range"] else "OUTSIDE"
    print(f"{len(articles)} articles -> {len(passages)} passages ({n_raw_paras} raw paragraphs); "
          f"{flag} the target range {col['n_passages_min']}-{col['n_passages_max']}. "
          f"API requests this run: {client.n_requests}")


if __name__ == "__main__":
    main()
