import pytest

from royalties import allocate


def test_split_diamond_once():
    parents = {"d": ["b", "c"], "b": ["a"], "c": ["a"], "a": []}
    authors = dict(zip("abcd", "ABCD"))
    assert allocate(100, {"d": 5}, parents, authors) == {
        "A": 10,
        "B": 10,
        "C": 10,
        "D": 70,
    }
    authors["a"] = "D"
    assert allocate(100, {"d": 5}, parents, authors) == {"B": 15, "C": 15, "D": 70}
    assert allocate(100, {"d": -3}, parents, authors) == {}
    parents["a"] = ["d"]
    with pytest.raises(ValueError):
        allocate(100, {"d": 5}, parents, authors)
