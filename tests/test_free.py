from dataclasses import replace


def test_free_prompt_never_sees_hidden_solution_or_menu():
    from frontier.free import goals, prompt, arms
    from frontier.tasks import submissions

    rows = goals("test")
    assert len({r.unit.statement for r in rows}) == 24
    assert len(arms()) == 13
    for row in rows:
        altered = replace(row.unit, proof="SENTINEL", training="SENTINEL")
        text = prompt(altered, submissions()[:4])
        assert text == prompt(row.unit, submissions()[:4])
        assert "SENTINEL" not in text and "Answer:" not in text
        assert text.endswith(":=")


def test_lean_scores_alternatives_and_isolates_invalid_terms():
    from frontier.judge import accepted
    from protocol import Unit

    u = Unit("target", "n + 3 = 3 + n", "Nat.add_comm n 3", "fixture")
    terms = [
        "by exact Eq.symm (Nat.add_comm 3 n)",
        "Nat.add_comm n 4",
        "sorry",
        "rfl",
        "RF.target n",
        "Nat.add_comm n 3",
        "by exact Nat.add_comm n 3\n#eval 1",
    ]
    assert accepted([(u, s) for s in terms]) == [
        True,
        False,
        False,
        False,
        False,
        True,
        False,
    ]


def test_free_contest_requires_all_paired_ablations():
    from frontier.free_report import report
    import pytest

    with pytest.raises(ValueError, match="missing"):
        report("seed", [])
