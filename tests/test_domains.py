import pytest
from protocol import Unit
from verifier import verify


def test_lean_conjunction_requires_both_proofs():
    goal = "n <= 1234 + n ∧ m <= 1234 + m"
    left = "Nat.le_add_left n 1234"
    right = "Nat.le_add_left m 1234"
    good = Unit("both", goal, f"And.intro ({left}) ({right})", "logic")
    assert not verify([good])["both"].axioms
    with pytest.raises(ValueError):
        verify([Unit("wrong", goal, f"And.intro ({left}) ({left})", "logic")])
