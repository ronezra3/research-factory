from dataclasses import replace
import pytest

from protocol import Unit
from verifier import Registry, verify

a = Unit("first", "n + 1 = 1 + n", "Nat.add_comm n 1", "example")
b = Unit("second", "1 + n = n + 1", "Eq.symm (RF.first n)", "next", ("first",))


def test_elaborated_dependencies():
    results = verify((b, a))
    assert results["second"].dependencies == ("first",)
    assert results["second"].graph_matches
    assert "Nat.add_comm" in results["first"].constants
    assert results["first"].axioms == ()


def test_registry():
    reg = Registry()
    reg.accept((a,))
    with pytest.raises(ValueError, match="duplicate"):
        reg.accept((replace(a, name="copy", statement="n+1=1+n"),))
    result = reg.accept((replace(b, dependencies=()),))
    assert not result["second"].graph_matches
    assert result["second"].dependencies == ("first",)
    fake = Unit("fake", "2 + 2 = 4", "rfl", "data", ("first",))
    assert not reg.accept((fake,))["fake"].graph_matches


@pytest.mark.parametrize(
    "term",
    [
        "sorry",
        "admit",
        "axiom foo",
        "rfl\n#eval 1",
        "unsafe",
        "import Lean",
        "by exact rfl",
    ],
)
def test_invalid_syntax(term):
    with pytest.raises(ValueError):
        verify((replace(a, proof=term),))


def test_wrong_proposition():
    with pytest.raises(ValueError, match="Lean rejected"):
        verify((replace(a, statement="n + 1 = 2 + n"),))


def test_vacuous():
    with pytest.raises(ValueError):
        verify((replace(a, statement="n = n", proof="rfl"),))


def test_known_library_statement():
    found = verify((Unit("zero", "n + 0 = n", "Nat.add_zero n", "zero"),))
    assert "Nat.add_zero" in found["zero"].library_matches
