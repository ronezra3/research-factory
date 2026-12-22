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


def test_published_proofs_recheck_and_unit_net_is_reproducible():
    import json
    from pathlib import Path
    from frontier.free import goals
    from frontier.judge import accepted
    from royalties.net import effect

    root = Path(__file__).parents[1] / "results"
    d = json.loads((root / "free.json").read_text())
    records = [
        json.loads(line)
        for line in (root / "free-terms.jsonl").read_text().splitlines()
    ]
    rows = goals(d["seed"])
    proofs = set()
    for record in records:
        arm = d["arms"][record["arm"]]
        assert arm["solved"] == arm["mask"].count("1")
        for row, t, bit in zip(rows, record["terms"], arm["mask"], strict=True):
            if bit == "1":
                proofs.add((row.unit, t))
    assert proofs and all(accepted(sorted(proofs, key=lambda p: (p[0].name, p[1]))))
    for i in range(8):
        unit = d["units"][f"u{i}"]
        observed = effect(
            d["arms"]["research" if i < 4 else "volume"]["mask"],
            d["arms"][f"without{i}"]["mask"],
        )
        assert (observed.gained, observed.lost, observed.net) == (
            unit["gained"],
            unit["lost"],
            unit["net"],
        )
