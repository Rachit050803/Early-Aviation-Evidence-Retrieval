"""Offline tests of the Phase 1d splitting rules (section dropping, merging, slugs)."""
from src.build_collection import is_dropped, merge_paragraphs, slugify, split_sections

DROP = {"references", "notes", "see also", "further reading", "sources"}

TEXT = """Lead paragraph one.

== History ==
First history paragraph.
=== Early years ===
Early years text.
== See also ==
Some link
=== Sub of see also ===
Should be dropped too.
== Legacy ==
Legacy text.
== Notes and references ==
[1] a citation
"""


def test_split_sections_drops_sections_and_their_subsections() -> None:
    sections, dropped = split_sections(TEXT, DROP)
    assert sections == [
        ("Lead", ["Lead paragraph one."]),
        ("History", ["First history paragraph."]),
        ("History > Early years", ["Early years text."]),
        ("Legacy", ["Legacy text."]),
    ]
    assert dropped == ["See also", "Notes and references"]


def test_is_dropped_handles_combinations_only() -> None:
    assert is_dropped("Sources and further reading", DROP)
    assert is_dropped("Notes", DROP)
    assert not is_dropped("Notes on the design", DROP)
    assert not is_dropped("History", DROP)


def words(n: int, tag: str = "w") -> str:
    return " ".join(f"{tag}{i}" for i in range(n))


def test_merge_short_into_following() -> None:
    paras = [words(5, "a"), words(25, "b"), words(30, "c")]
    out = merge_paragraphs(paras, min_words=20, min_keep=5)
    assert out == [words(5, "a") + "\n" + words(25, "b"), words(30, "c")]


def test_consecutive_short_paragraphs_accumulate() -> None:
    paras = [words(8, "a"), words(8, "b"), words(8, "c"), words(40, "d")]
    out = merge_paragraphs(paras, min_words=20, min_keep=5)
    assert out == ["\n".join([words(8, "a"), words(8, "b"), words(8, "c")]), words(40, "d")]


def test_short_tail_joins_previous_and_tiny_section_is_dropped() -> None:
    assert merge_paragraphs([words(30, "a"), words(4, "b")], 20, 5) == [words(30, "a") + "\n" + words(4, "b")]
    assert merge_paragraphs([words(12, "a")], 20, 5) == [words(12, "a")]
    assert merge_paragraphs([words(3, "a")], 20, 5) == []


def test_slugify() -> None:
    assert slugify("Ader Éole") == "ader_eole"
    assert slugify("Manly–Balzer engine") == "manly_balzer_engine"
    assert slugify("Charlie Taylor (mechanic)") == "charlie_taylor_mechanic"
