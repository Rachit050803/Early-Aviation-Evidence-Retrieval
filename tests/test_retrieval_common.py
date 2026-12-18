"""Tests for source-article exclusion and TREC run I/O."""
from pathlib import Path

from src.retrieval_common import exclude_and_cut, read_trec, write_trec

PID_ARTICLE = {"src_0": "Source", "src_1": "Source", "a_0": "A", "b_0": "B", "c_0": "C"}


def test_exclusion_happens_before_cutoff() -> None:
    scored = [("src_0", 9.0), ("src_1", 8.0), ("a_0", 3.0), ("b_0", 2.0), ("c_0", 1.0)]
    # With depth 2, cutting first would leave only source passages; excluding first keeps 2 other passages.
    assert exclude_and_cut(scored, PID_ARTICLE, "Source", 2) == [("a_0", 3.0), ("b_0", 2.0)]


def test_ties_break_by_pid() -> None:
    scored = [("c_0", 1.0), ("a_0", 1.0), ("b_0", 1.0)]
    assert [p for p, _ in exclude_and_cut(scored, PID_ARTICLE, "Source", 3)] == ["a_0", "b_0", "c_0"]


def test_trec_roundtrip(tmp_path: Path) -> None:
    run = {"Q02": [("a_0", 2.5), ("b_0", 1.0)], "Q01": [("c_0", 0.5)]}
    path = tmp_path / "x.txt"
    write_trec(path, run, "tag")
    lines = path.read_text().splitlines()
    assert lines[0] == "Q01 Q0 c_0 1 0.500000 tag"
    assert lines[1] == "Q02 Q0 a_0 1 2.500000 tag"
    assert read_trec(path) == run


def test_ce_query_text_variants() -> None:
    from src.ce_rerank import query_text
    q = {"claim": "C.", "narrative": "N."}
    assert query_text(q, "claim", None) == "C."
    assert query_text(q, "claim+narrative", "{claim} {narrative}") == "C. N."
