from fractions import Fraction
import pytest
from royalties.citations import distribute


def test_unique_prior_units_with_multiple_paths_and_common_owners():
    parents = {
        "new": ("a", "b", "shared", "alias"),
        "a": ("shared",),
        "b": ("shared",),
        "shared": (),
        "alias": (),
    }
    owners = {"new": "lab", "a": "alice", "b": "alice", "shared": "bob", "alias": "lab"}
    result = distribute(10000, {"new": 1}, parents, owners, 3000)
    assert result.balances() == {"lab": 7000, "alice": 1500, "bob": 1500}
    assert len([r for r in result.lines if r.citation == "shared"]) == 1
    assert not any(r.citation == "alias" for r in result.lines)
    assert result.reserve == 0
    assert {r.citation for r in result.lines if r.distance} == {"a", "b", "shared"}


def test_negative_zero_and_fractional_utility():
    parents = {"red": (), "blue": (), "bad": ()}
    owners = {u: u for u in parents}
    out = distribute(
        100,
        {"red": Fraction(1, 3), "blue": Fraction(2, 3), "bad": -3},
        parents,
        owners,
        3000,
    )
    assert out.balances() == {"red": 33, "blue": 66} and out.reserve == 1
    assert distribute(100, {"red": 0}, parents, owners, 3000).reserve == 100
