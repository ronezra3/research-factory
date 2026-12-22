import pytest
from protocol import Unit
from verifier import verify

a = Unit("first","n + 1 = 1 + n","Nat.add_comm n 1","example")
b = Unit("second","1 + n = n + 1","Eq.symm (RF.first n)","next",("first",))

def test_elaborated_dependencies():
    results = verify((b,a))
    assert results["second"].dependencies == ("first",)
    assert results["second"].bonus
    assert "Nat.add_comm" in results["first"].constants
    assert results["first"].axioms == ()
