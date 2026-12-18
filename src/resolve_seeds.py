"""Phase 1b: resolve seed titles to canonical title, pageid and latest revid via the MediaWiki API.

Usage (from the project root):
    python -m src.resolve_seeds            # uses cached API responses if present
    python -m src.resolve_seeds --refresh  # re-query Wikipedia (new revids)

Outputs: data/seeds_resolved.tsv, data/seeds_resolved.meta.json, cached raw JSON in data/raw/seed_resolve/.
Nothing is substituted: missing, redirected, or disambiguation titles are only reported.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any
from urllib.parse import quote

from src.config import load_config, project_path
from src.wiki_api import WikiClient

BATCH_SIZE = 50  # MediaWiki limit for titles= per request (anonymous clients)
COLUMNS = [
    "seed_title", "status", "canonical_title", "pageid", "revid", "length_bytes",
    "path", "redirect_fragment", "disambiguation", "duplicate_of", "url",
]


def read_seeds(path: Path) -> list[str]:
    """Read seed titles, one per line, skipping blanks and '#' comments."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.lstrip().startswith("#")]


def query_params(titles: list[str]) -> dict[str, Any]:
    """API parameters: follow redirects, get page info and the disambiguation flag."""
    return {
        "action": "query",
        "titles": "|".join(titles),
        "redirects": 1,
        "prop": "info|pageprops",
        "ppprop": "disambiguation",
    }


def fetch_batches(seeds: list[str], raw_dir: Path, refresh: bool, client: WikiClient | None) -> list[dict]:
    """Return one cached-or-fetched record {request, fetched_at, response} per batch of titles."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for i in range(0, len(seeds), BATCH_SIZE):
        batch = seeds[i : i + BATCH_SIZE]
        cache = raw_dir / f"query_batch_{i // BATCH_SIZE + 1:02d}.json"
        if cache.exists() and not refresh:
            rec = json.loads(cache.read_text(encoding="utf-8"))
            if rec["request"]["titles"] == "|".join(batch):
                records.append(rec)
                continue
        assert client is not None
        params = query_params(batch)
        rec = {
            "request": params,
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "response": client.get(params),
        }
        cache.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        records.append(rec)
    return records


def wiki_url(title: str) -> str:
    """Canonical English Wikipedia URL for a title."""
    return "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"), safe="()_,'!-.:")


def resolve(seeds: list[str], responses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Map each seed through normalization and redirects to its page; classify the outcome."""
    norm: dict[str, str] = {}
    redir: dict[str, dict[str, Any]] = {}
    pages: dict[str, dict[str, Any]] = {}
    for data in responses:
        q = data.get("query", {})
        for n in q.get("normalized", []):
            norm[n["from"]] = n["to"]
        for r in q.get("redirects", []):
            redir[r["from"]] = r
        for p in q.get("pages", []):
            pages[p["title"]] = p

    rows: list[dict[str, Any]] = []
    first_seed_for_page: dict[int, str] = {}
    for seed in seeds:
        path = [seed]
        title = norm.get(seed, seed)
        if title != seed:
            path.append(title)
        fragment = ""
        seen = {title}
        while title in redir:  # follow (possibly chained) redirects
            r = redir[title]
            title = r["to"]
            fragment = r.get("tofragment", "") or fragment
            path.append(title)
            if title in seen:
                break
            seen.add(title)
        page = pages.get(title, {})
        row: dict[str, Any] = dict.fromkeys(COLUMNS, "")
        row.update(seed_title=seed, path=" -> ".join(path), redirect_fragment=fragment)

        if not page or page.get("missing"):
            row["status"] = "missing"
        elif page.get("invalid"):
            row["status"] = "invalid"
            row["path"] += f" ({page.get('invalidreason', '')})"
        else:
            redirected = any(t in redir for t in path)
            row.update(
                status="redirect" if redirected else ("normalized" if len(path) > 1 else "ok"),
                canonical_title=page["title"],
                pageid=page["pageid"],
                revid=page.get("lastrevid", ""),
                length_bytes=page.get("length", ""),
                disambiguation="yes" if "disambiguation" in page.get("pageprops", {}) else "",
                url=wiki_url(page["title"]),
            )
            pid = page["pageid"]
            if pid in first_seed_for_page:
                row["duplicate_of"] = first_seed_for_page[pid]
            else:
                first_seed_for_page[pid] = seed
        rows.append(row)
    return rows


def write_outputs(rows: list[dict[str, Any]], records: list[dict], cfg: dict[str, Any], out: Path) -> dict:
    """Write the TSV and its .meta.json; return the meta dict."""
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    meta = {
        "script": "src.resolve_seeds",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "api_url": cfg["wikipedia"]["api_url"],
        "user_agent": cfg["wikipedia"]["user_agent"],
        "fetched_at": sorted({r["fetched_at"] for r in records}),
        "api_params": {k: v for k, v in query_params([]).items() if k != "titles"},
        "n_seeds": len(rows),
        "status_counts": dict(Counter(r["status"] for r in rows)),
        "python": platform.python_version(),
        "packages": {"requests": version("requests"), "pyyaml": version("pyyaml")},
    }
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


def report(rows: list[dict[str, Any]]) -> None:
    """Print a summary, listing every seed that needs a human look."""
    print(f"Resolved {len(rows)} seed titles: {dict(Counter(r['status'] for r in rows))}")
    flagged = [r for r in rows if r["status"] != "ok" or r["disambiguation"] or r["duplicate_of"]]
    if not flagged:
        print("All seeds resolved directly to an article (no redirects, missing, or disambiguation pages).")
        return
    print("\nNeeds review (nothing was substituted):")
    for r in flagged:
        extra = []
        if r["redirect_fragment"]:
            extra.append(f"section #{r['redirect_fragment']}")
        if r["disambiguation"]:
            extra.append("DISAMBIGUATION PAGE")
        if r["duplicate_of"]:
            extra.append(f"same page as seed '{r['duplicate_of']}'")
        tail = f"  [{'; '.join(extra)}]" if extra else ""
        print(f"  {r['status']:<10} {r['path']}{tail}")


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true", help="ignore cached responses and re-query the API")
    args = ap.parse_args()

    cfg = load_config()
    paths = cfg["paths"]
    seeds = read_seeds(project_path(paths["seed_titles"]))
    if len(set(seeds)) != len(seeds):
        raise SystemExit("seed_titles.txt contains duplicate lines")
    client = WikiClient.from_config(cfg)
    records = fetch_batches(seeds, project_path(paths["seed_raw_dir"]), args.refresh, client)
    rows = resolve(seeds, [r["response"] for r in records])
    out = project_path(paths["seeds_resolved"])
    write_outputs(rows, records, cfg, out)
    print(f"API requests sent this run: {client.n_requests} (cached batches reused: {len(records) - client.n_requests})")
    report(rows)
    print(f"\nWrote {out.relative_to(project_path('.'))} and {out.with_suffix('.meta.json').name}")


if __name__ == "__main__":
    main()
