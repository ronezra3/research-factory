from protocol import Unit
from verifier import verify
import pytest


def test_extended_nat_language():
    batch = [
        Unit("dist", "a * (b + c) = a * b + a * c", "Nat.mul_add a b c", "distribute"),
        Unit("lower", "m <= m + n", "Nat.le_add_right m n", "bound"),
        Unit("succ", "n < n + 1", "Nat.lt_succ_self n", "strict"),
        Unit("step", "a + b = b + a", "Nat.add_comm a b", "swap"),
        Unit(
            "reuse",
            "a + b + c = b + a + c",
            "congrArg (fun t => t + c) (RF.step a b)",
            "rewrite",
            ("step",),
        ),
        Unit("power", "n ^ (m + 1) = n ^ m * n", "Nat.pow_succ n m", "power"),
    ]
    results = verify(batch)
    assert results["reuse"].dependencies == ("step",)
    assert all(not r.axioms for r in results.values())
    assert "Nat.add_comm" in results["step"].library_matches


def test_transitive_propext_rejected():
    with pytest.raises(ValueError, match="Lean rejected"):
        verify([Unit("power", "n ^ 2 = n * n", "Nat.pow_two n", "propext")])


@pytest.mark.parametrize(
    "s", ["a -- comment = b", "x < x", "n = n := by sorry", "a = b\n#eval 1"]
)
def test_reject_unsupported_input(s):
    with pytest.raises(ValueError):
        verify([Unit("bad", s, "rfl", "bad")])


def test_induction_and_bounded_hypothesis():
    batch = [
        Unit("ind", "0 + n = n", "induct n | rfl | congrArg Nat.succ ih", "induction"),
        Unit(
            "mono",
            "a <= b -> a + c <= b + c",
            "Nat.add_le_add_right h c",
            "monotonicity",
        ),
        Unit(
            "ref",
            "x <= y -> x + 2 <= y + 2",
            "RF.mono x y 2 h",
            "application",
            ("mono",),
        ),
    ]
    result = verify(batch)
    assert "Nat.rec" in result["ind"].constants
    assert result["ref"].graph_matches and result["ref"].dependencies == ("mono",)


@pytest.mark.parametrize(
    "statement", ["2 < 1 -> n = n + 1", "x < x -> x = 1", "a <= b -> a <= b"]
)
def test_obvious_vacuity(statement):
    with pytest.raises(ValueError, match="vacuous"):
        verify([Unit("bad", statement, "h", "not useful")])
