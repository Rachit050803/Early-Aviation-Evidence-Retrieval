"""Offline tests of the Phase 2 query-spec validator."""
from src.build_queries import validate

PASSAGES = {"a_0001": {"pid": "a_0001", "article": "A", "text": "First sentence.\nThe claim sentence is here."}}
GOOD = {"qid": "Q01", "source_pid": "a_0001", "verbatim": "The claim sentence is here.",
        "narrative": "Grade 3: x. Grade 2: y. Grade 1: z."}


def test_valid_spec_has_no_problems() -> None:
    assert validate([GOOD], PASSAGES, 1) == []


def test_detects_missing_sentence_pid_and_grades() -> None:
    bad = [{**GOOD, "verbatim": "Not in the passage."},
           {**GOOD, "qid": "Q02", "source_pid": "zzz"},
           {**GOOD, "qid": "Q03", "narrative": "Grade 3 only."}]
    problems = validate(bad, PASSAGES, 3)
    assert any("Q01" in p and "not found" in p for p in problems)
    assert any("Q02" in p and "not in passages" in p for p in problems)
    assert any("Q03" in p and "narrative" in p for p in problems)


def test_detects_wrong_query_count() -> None:
    assert validate([GOOD], PASSAGES, 20)
