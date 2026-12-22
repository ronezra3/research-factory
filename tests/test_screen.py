from verifier import verify
from protocol import Unit


def test_library_specializations_are_visible_to_reviewer():
    data = verify(
        (
            Unit("plus", "n + 13 = 13 + n", "Nat.add_comm n 13", "addition"),
            Unit("times", "n * 7 = 7 * n", "Nat.mul_comm n 7", "multiplication"),
        )
    )
    assert "Nat.add_comm" in data["plus"].instances
    assert "Nat.mul_comm" not in data["plus"].instances
    assert "Nat.mul_comm" in data["times"].instances
    assert not data["plus"].library_matches
