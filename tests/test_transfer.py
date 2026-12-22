from training.transfer import split, evaluate_block, validate
import pytest


def test_middle_position_never_seen_in_fitting_and_budget_equal():
    data = split(0)
    assert {r.position for r in data["base"] + data["train"]} == {0, 2}
    assert {r.position for r in data["transfer"]} == {1}
    assert len(set(r.number for r in data["transfer"])) == 16
    assert len(set(len(r.tokens()) for rows in data.values() for r in rows)) == 1
    result = evaluate_block(data, 0, warmup=1, steps=2)
    assert len({r["tokens"] for r in result["arms"].values()}) == 1
    assert result["arms"]["balanced"]["transfer"]["count"] == 32
    data["transfer"][0] = data["train"][0]
    with pytest.raises(ValueError):
        validate(data)


def test_targeted_replacement_adds_no_examples_or_new_numbers():
    from training.transfer import adaptation

    d = split(3)
    control = adaptation(d, "balanced")
    targeted = adaptation(d, "targeted")
    assert len(control) == len(targeted) == 48
    assert [r.number for r in control] == [r.number for r in targeted]
    assert [sum(r.position == i for r in targeted) for i in range(3)] == [16, 16, 16]
    assert not set(targeted) & set(d["transfer"])
