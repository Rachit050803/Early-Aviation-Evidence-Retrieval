"""Phase 8: LLM relevance judge for the agreement check (labels go ONLY to qrels/llm_judgments.jsonl).

Steps (from the project root):
  python -m src.llm_judge --sample            # draw the seeded 25% sample of the judged pool -> pool/llm_sample.tsv
                                              # and write a blind packet pool/llm_packet.md (no human labels)
  python -m src.llm_judge --api               # label the sample through the API (set llm_judge.model in config.yaml; needs credentials:
                                              #   `ant auth login` or ANTHROPIC_API_KEY)
  python -m src.llm_judge --import PATH --model NAME   # or append labels produced elsewhere from a TSV
                                              #   qid<TAB>pid<TAB>label[<TAB>reason]
Then:  python -m src.agreement

The LLM sees exactly what the human judge saw: claim, narrative, the grade scale, and the passage text.
It never sees the main labels, the systems, ranks or scores. Already-labelled pairs are skipped on re-run.
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import load_config, project_path
from src.judge import latest_judgments, render_item
from src.retrieval_common import load_jsonl

Pair = tuple[str, str]

INSTRUCTIONS = (
    "You are judging passages for an information retrieval test collection about early aviation history. "
    "Each item gives a claim taken from a Wikipedia article, a narrative written by the assessor that says what "
    "earns each grade, and a passage from a different Wikipedia article. Grade how useful the passage is as "
    "evidence for checking the claim, following the narrative's grade lines strictly. A passage that only "
    "mentions the same person or aircraft without helping to check the claim is not evidence. You are not "
    "deciding whether the claim is true. Use only the text shown; do not rely on outside knowledge.\n"
    "Scale: 3 = directly supports or contradicts the claim; 2 = partial support, a caveat, or context that "
    "changes how the claim should be read; 1 = on topic (same aviator, aircraft, or event) but no help in "
    "checking the claim; 0 = not relevant."
)

LABEL_SCHEMA = {
    "type": "object",
    "properties": {"reason": {"type": "string"}, "label": {"type": "integer", "enum": [0, 1, 2, 3]}},
    "required": ["reason", "label"],
    "additionalProperties": False,
}


def draw_sample(judged: list[Pair], fraction: float, seed: int) -> list[Pair]:
    """Seeded simple random sample of round(fraction * N) judged pairs, returned in qid/pid order."""
    n = max(1, round(fraction * len(judged)))
    return sorted(random.Random(seed).sample(sorted(judged), n))


def read_sample(path: Path) -> list[Pair]:
    lines = path.read_text(encoding="utf-8").splitlines()[1:]
    return [tuple(line.split("\t")[:2]) for line in lines if line.strip()]  # type: ignore[misc]


def append_llm(path: Path, qid: str, pid: str, label: int, model: str, reason: str) -> None:
    """Append one LLM label (append-only file, latest record wins)."""
    if label not in (0, 1, 2, 3):
        raise ValueError(f"label must be 0-3, got {label}")
    rec = {"qid": qid, "pid": pid, "label": label, "model": model, "reason": reason,
           "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def label_with_api(item_text: str, model: str) -> tuple[int, str, str]:
    """One Messages API call with a JSON-schema constrained answer; returns (label, reason, model that served it)."""
    import anthropic

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=model,
        max_tokens=2000,
        system=INSTRUCTIONS,
        output_config={"effort": "medium",
                       "format": {"type": "json_schema", "schema": LABEL_SCHEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # rerun on a fallback model if a safety classifier declines
        messages=[{"role": "user", "content": item_text}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("request refused by every model in the fallback chain")
    text = next(b.text for b in response.content if b.type == "text")
    data = json.loads(text)
    return int(data["label"]), str(data["reason"]), response.model


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--api", action="store_true")
    ap.add_argument("--import", dest="import_path")
    ap.add_argument("--model", help="model name recorded with imported labels")
    args = ap.parse_args()

    cfg = load_config()
    lj = cfg["llm_judge"]
    pool_dir = project_path(cfg["paths"]["pool_dir"])
    sample_path, packet_path = pool_dir / "llm_sample.tsv", pool_dir / "llm_packet.md"
    out_path = project_path(cfg["paths"]["llm_judgments"])
    queries = {q["qid"]: q for q in load_jsonl(project_path(cfg["paths"]["queries"]))}
    passages = {p["pid"]: p for p in load_jsonl(project_path(cfg["paths"]["passages"]))}
    labels = {int(k): v for k, v in cfg["judging"]["labels"].items()}

    if args.sample:
        judged = list(latest_judgments(project_path(cfg["paths"]["judgments"])))
        sample = draw_sample(judged, lj["sample_fraction"], lj["sample_seed"])
        sample_path.write_text("qid\tpid\n" + "".join(f"{q}\t{p}\n" for q, p in sample), encoding="utf-8")
        parts = [f"# LLM judging packet ({len(sample)} items)\n\n{INSTRUCTIONS}\n"]
        parts += [f"\n## {q} | {p}\n\n{render_item(queries[q], passages[p], labels)}\n" for q, p in sample]
        packet_path.write_text("".join(parts), encoding="utf-8")
        print(f"sampled {len(sample)} of {len(judged)} judged pairs (fraction {lj['sample_fraction']}, "
              f"seed {lj['sample_seed']}) -> {sample_path.name}, {packet_path.name}")

    if args.api or args.import_path:
        sample = set(read_sample(sample_path))
        done = set(latest_judgments(out_path))
        if args.import_path:
            if not args.model:
                raise SystemExit("--import needs --model")
            n = 0
            for line in Path(args.import_path).read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                qid, pid, label, *rest = line.split("\t")
                if (qid, pid) not in sample:
                    raise SystemExit(f"{qid} {pid} is not in the LLM sample")
                if (qid, pid) in done:
                    continue
                append_llm(out_path, qid, pid, int(label), args.model, rest[0] if rest else "")
                n += 1
            print(f"appended {n} LLM labels")
        else:
            if not lj.get("model"):
                raise SystemExit("set llm_judge.model in config.yaml before running --api")
            for qid, pid in sorted(sample - done):
                label, reason, served_by = label_with_api(render_item(queries[qid], passages[pid], labels),
                                                          lj["model"])
                append_llm(out_path, qid, pid, label, served_by, reason)
                print(f"{qid} {pid}: {label}")


if __name__ == "__main__":
    main()
