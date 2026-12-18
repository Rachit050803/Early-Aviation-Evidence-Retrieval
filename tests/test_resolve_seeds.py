"""Offline test of seed resolution logic against a hand-built API response (no network)."""
from src.resolve_seeds import resolve

FAKE = {
    "query": {
        "normalized": [{"from": "lower case", "to": "Lower case"}],
        "redirects": [
            {"from": "Old name", "to": "New name"},
            {"from": "Lower case", "to": "Target", "tofragment": "Section"},
            {"from": "Alias", "to": "New name"},
        ],
        "pages": [
            {"pageid": 1, "ns": 0, "title": "Plain", "lastrevid": 11, "length": 100},
            {"pageid": 2, "ns": 0, "title": "New name", "lastrevid": 22, "length": 200},
            {"pageid": 3, "ns": 0, "title": "Target", "lastrevid": 33, "length": 300},
            {"pageid": 4, "ns": 0, "title": "Dab", "lastrevid": 44, "pageprops": {"disambiguation": ""}},
            {"ns": 0, "title": "Nope", "missing": True},
        ],
    }
}


def test_resolve_classifies_each_case() -> None:
    seeds = ["Plain", "Old name", "lower case", "Dab", "Nope", "Alias"]
    rows = {r["seed_title"]: r for r in resolve(seeds, [FAKE])}

    assert rows["Plain"]["status"] == "ok" and rows["Plain"]["revid"] == 11
    assert rows["Old name"]["status"] == "redirect"
    assert rows["Old name"]["canonical_title"] == "New name"
    assert rows["lower case"]["path"] == "lower case -> Lower case -> Target"
    assert rows["lower case"]["redirect_fragment"] == "Section"
    assert rows["Dab"]["disambiguation"] == "yes"
    assert rows["Nope"]["status"] == "missing" and rows["Nope"]["pageid"] == ""
    assert rows["Alias"]["duplicate_of"] == "Old name"
