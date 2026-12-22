import pytest
from fractions import Fraction
from attribution.impact import measure


def test_exact_breakdown_and_signed_interactions():
    def utility(seed, s):
        return (
            seed
            + 8 * ("a" in s)
            + 4 * ("b" in s)
            - 6 * ({"a", "b"} <= s)
            - 2 * ("negative" in s)
        )

    r = measure(("a", "b", "negative"), utility, 8)
    assert r.delta == 4
    assert r.evaluations == 64
    a, b, bad = r.units
    assert (a.shapley, b.shapley, bad.shapley) == (5, 1, -2)
    assert (a.alone, a.leave_one_out) == (8, 2)
    assert a.standard_error == 0
    assert r.interactions[("a", "b")] == -6
    assert sum(u.shapley for u in r.units) == r.delta


def test_variation_and_no_positive_credit_for_uncertainty():
    r = measure(["x"], lambda seed, s: (seed - 3) if s else 0, 8)
    assert r.units[0].shapley == Fraction(1, 2)
    assert r.units[0].standard_error > 0.8
    assert r.weights() == {}
    with pytest.raises(ValueError):
        measure(["x", "x"], lambda *_: 1, 8)


def test_lineage_replay_shares_joint_value_across_required_proofs():
    from attribution.impact import lineage_impact

    base = measure(("x", "y"), lambda seed, s: 6 * ("x" in s) + 3 * ("y" in s), 2)
    result = lineage_impact(
        base, {"x": ("b", "a"), "b": ("a",), "a": (), "y": ("a",), "other": ()}
    )
    assert {u.uid: u.shapley for u in result.units} == {
        "a": Fraction(7, 2),
        "b": 2,
        "x": 2,
        "y": Fraction(3, 2),
    }
    assert result.delta == base.delta
    assert result.evaluations == 32
