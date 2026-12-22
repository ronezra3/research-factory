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


def test_linked_aliases_get_no_self_royalty():
    from royalties import allocate_linked

    parents = {"d": ["c", "b"], "c": ["a"], "b": ["a"], "a": []}
    names = {"a": "old", "b": "self_2", "c": "old_2", "d": "self"}
    identities = {"old": "old", "old_2": "old", "self_2": "self", "self": "self"}
    assert allocate_linked(100, {"d": 1}, parents, names, identities) == {
        "old": 30,
        "self": 70,
    }
    with pytest.raises(ValueError):
        allocate_linked(100, {"d": 1}, parents, names, {})


def test_invariant_under_many_paths():
    from random import Random

    rng = Random(782)
    for size in range(1, 90):
        parents = {j: rng.sample(range(j), min(5, j)) for j in range(size)}
        owners = {j: j % 7 for j in parents}
        weights = {j: rng.randint(-10, 30) for j in parents}
        bps = rng.randrange(10001)
        paid = allocate(100003, weights, parents, owners, bps)
        assert 0 <= sum(paid.values()) <= 100003
        assert paid == allocate(
            100003, dict(reversed(list(weights.items()))), parents, owners, bps
        )
