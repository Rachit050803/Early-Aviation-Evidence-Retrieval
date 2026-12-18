# Retrieving Evidence for Contested Statements in Early Aviation History

CS6200 Information Retrieval final project 

Repository: [github.com/Rachit050803/Early-Aviation-Evidence-Retrieval](https://github.com/Rachit050803/Early-Aviation-Evidence-Retrieval)

Who flew first is disputed, and Wikipedia states many of these claims in single sentences. Given one such sentence (a "claim"), this system ranks paragraphs from *other* Wikipedia articles by how useful they are as evidence: passages that support the claim, qualify it, or contradict it. It does not decide whether the claim is true.

The problem studied is **on-topic but useless passages**. A passage that names the same aviator, aircraft or year can still say nothing that helps check the claim, and such passages crowd real evidence out of the top ranks.

## Main result

A cross-encoder reranker over BM25 is the best system. Giving the reranker the query's narrative as well as the claim made it significantly worse.

| Run | What it is | nDCG@10 | P@10 |
|---|---|---|---|
| `ce` | BM25 top 50, reranked by a cross-encoder with the claim as the query | **0.843** | **0.695** |
| `ce_narr` | Same as `ce`, with claim + narrative as the query | 0.761 | 0.595 |
| `dense_bge` | Bi-encoder BAAI/bge-base-en-v1.5 | 0.761 | 0.595 |
| `dense_minilm` | Bi-encoder sentence-transformers/all-MiniLM-L6-v2 | 0.753 | 0.595 |
| `bm25` | BM25 over the full collection | 0.725 | 0.575 |

- **Significance:** `ce_narr` scores 0.082 nDCG@10 below `ce` (paired randomization test, two-sided, 10,000 permutations, p = 0.006). It is better on 5 of the 20 queries and worse on 15.
- **Label agreement:** on a seeded 25% sample (116 pairs), a second LLM pass agrees with the main labels at weighted Cohen's kappa 0.893 (linear) and 0.945 (quadratic).
- **Failure analysis:** ten top-3 failures fall into three groups: a different subject with the same claim pattern, the right subject but the wrong aspect, and narrative drift. See `results/failure_analysis.md`.

## Test collection

| Part | Size | File |
|---|---|---|
| Articles | 120 English Wikipedia articles, fetched 2026-12-10 | `data/articles.tsv`, `data/articles_final.txt` |
| Passages | 2,674 paragraphs, median 70 words | `data/passages.jsonl` |
| Queries | 20 claims, each with a narrative that says what earns each grade | `queries/queries.jsonl` |
| Judged pool | 463 query–passage pairs (top 10 of every run, deduplicated) | `pool/pool.tsv` |
| Relevance labels | 0–3 for every pooled pair | `qrels/qrels.txt`, `qrels/judgments.jsonl` |

**Splitting.** References, Notes, Citations, Sources, Bibliography, Further reading, External links, See also and Gallery sections are dropped. A paragraph under 20 words is merged into the next paragraph of the same section.

**Exclusion.** Each query's own source article is removed from that query's results in every system, before any cutoff is applied.

**Relevance scale.**

| Label | Meaning |
|---|---|
| 3 | Directly supports or contradicts the claim |
| 2 | Partial support, a caveat, or context that changes how the claim should be read |
| 1 | On topic (same aviator, aircraft or event) but no help in checking the claim |
| 0 | Not relevant |

**Labels.** An LLM assigned all 463 labels under my supervision, following each query's narrative; each record in `qrels/judgments.jsonl` says so in its note. The judging tool never shows which system retrieved a passage, its rank or its score. Both label sets in the agreement check come from an LLM, so the kappa measures consistency, not agreement with a human judge.

**Metrics.** nDCG@10 with the label as gain, and P@10 counting labels of 2 or higher as relevant. Unjudged passages count as 0. Both means are cross-checked against the `ir_measures` library.

## Repository layout

| Path | Contents |
|---|---|
| `config.yaml` | Every setting (seed 42) |
| `src/` | Code; each step runs as `python -m src.<name>` |
| `tests/` | Unit tests, including hand-computed checks of nDCG, P@10, weighted kappa and the randomization test |
| `data/` | Article list, cached Wikipedia API responses (`raw/`), passages and collection statistics |
| `queries/` | Claims and narratives (`queries_spec.yaml` is the editable source) |
| `runs/` | TREC run files, each with a `.meta.json` recording model, parameters, date and package versions |
| `pool/` | Judging pool and the blind packet used for the LLM agreement check |
| `qrels/` | Judgments (append-only; the latest record per pair wins), LLM check labels, TREC qrels |
| `results/` | Metrics, per-query scores, significance test, agreement, failure analysis |


## Setup

Python 3.13; everything runs on a laptop CPU.

```bash
git clone https://github.com/Rachit050803/Early-Aviation-Evidence-Retrieval.git
cd Early-Aviation-Evidence-Retrieval
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest            # 28 tests
```

## Reproducing the results

Run from the repository root. The steps that call the Wikipedia API (`build_collection` and the article-selection steps) reuse the cached responses in `data/raw/`; pass `--refresh` to fetch again.

```bash
python -m src.build_collection     # articles -> data/articles.tsv, data/passages.jsonl
python -m src.build_queries        # queries/queries_spec.yaml -> queries/queries.jsonl
python -m src.bm25_run             # runs/bm25.txt
python -m src.ce_rerank --run ce   # runs/ce.txt
python -m src.ce_rerank --run ce_narr
python -m src.dense_run --run dense_minilm
python -m src.dense_run --run dense_bge
python -m src.pool                 # pool/pool.tsv
python -m src.judge                # blind judging tool (--status, --export, --import)
python -m src.qrels                # qrels/qrels.txt from the latest judgment per pair
python -m src.evaluate             # results/per_query.csv, results/summary.csv
python -m src.llm_judge --sample   # 25% sample for the agreement check
python -m src.agreement            # results/agreement.json
python -m src.significance         # results/significance.json
```

The dense runs cache their embeddings in `data/emb/`, which is git-ignored and rebuilt on the first run.

**Article selection (optional).** The steps that produced the article list are kept for reference: `src.resolve_seeds`, `src.propose_candidates`, `src.propose_round2` and `src.candidate_report`. Their notes are in `data/articles_candidates.md`.
