import pytest
from protocol import Unit
from verifier import verify, render


def test_certify_tactic_chains_and_dependencies():
    data = [
        Unit("swap", "n + m = m + n", "by exact Nat.add_comm n m", "swap"),
        Unit(
            "lift", "n + m + 3 = m + n + 3", "by rw [RF.swap n m]", "rewrite", ("swap",)
        ),
        Unit(
            "both",
            "n <= n + m ∧ m < m + 1",
            "by constructor; apply Nat.le_add_right; exact Nat.lt_succ_self m",
            "split",
        ),
        Unit("rev", "n + m = m + n", "by symm; exact Nat.add_comm m n", "reverse"),
        Unit("refl", "n + 0 = n", "by rfl", "reflexivity"),
        Unit("given", "a = b -> b = a", "by symm; assumption", "assume"),
    ]
    checks = verify(data)
    assert checks["lift"].dependencies == ("swap",)
    assert all(r.graph_matches for r in checks.values())


@pytest.mark.parametrize(
    "body",
    [
        "sorry",
        "exact (by sorry)",
        "run_tac foo",
        "rw [Nat.add_comm]; #eval 1",
        "simp",
        "constructor; " * 9 + "rfl",
        "rw [Nat.add_comm, Nat.add_comm, Nat.add_comm, Nat.add_comm, Nat.add_comm]",
    ],
)
def test_tactic_boundary(body):
    with pytest.raises(ValueError):
        render(Unit("bad", "n + m = m + n", "by " + body, "bad"))


def test_tactic_batch_isolates_unfinished_wrong_and_invalid_scripts():
    from frontier.judge import accepted

    u = Unit("q", "(n + 3) + m = (3 + n) + m", "by rw [Nat.add_comm n 3]", "demo")
    scripts = [
        "by rw [Nat.add_comm n 3]",
        "by rw [Nat.add_comm n 9]",
        "by apply congrArg",
        "by sorry",
        "by rw [Nat.add_comm n 3]; rfl",
        "by exact congrArg (fun t => t + m) (Nat.add_comm n 3)",
    ]
    assert accepted([(u, s) for s in scripts]) == [
        True,
        False,
        False,
        False,
        False,
        True,
    ]
