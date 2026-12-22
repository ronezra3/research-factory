from training.language import build, run_trial
import pytest


def test_no_overlap_and_matched_budgets():
    data = build(37)
    assert len({x.statement for rows in data.values() for x in rows}) == sum(
        map(len, data.values())
    )
    assert {x.number for x in data["final"]}.isdisjoint(x.number for x in data["train"])
    a = run_trial(data, 3, steps=2, warmup=2)
    b = run_trial(data, 3, steps=2, warmup=2)
    assert a == b
    assert len(a["arms"]) == 4
    assert len({arm["tokens"] for arm in a["arms"].values()}) == 1
    assert (
        sum(a["shapley"].values())
        == a["arms"]["both"]["correct"] - a["arms"]["control"]["correct"]
    )
    data["final"][0] = data["train"][0]
    with pytest.raises(ValueError, match="overlap"):
        run_trial(data, 3, steps=2, warmup=2)


def test_kernel_corpus_and_same_reference():
    from training.language import certify

    data = build(14)
    assert certify(data) == 360
    a = run_trial(data, 2, steps=1, warmup=2)
    b = run_trial(data, 3, steps=1, warmup=2)
    assert a["reference"] == b["reference"]


def test_no_future_token_access():
    from training.language import Transformer
    import torch

    m = Transformer().eval()
    a = torch.tensor([[0, 1, 2, 3, 4, 5]])
    b = torch.tensor([[0, 1, 2, 7, 8, 9]])
    with torch.no_grad():
        assert torch.allclose(m(a)[0][:, :3], m(b)[0][:, :3], atol=1e-6)
    assert (
        run_trial(build(4), 2, 2, 2, "transformer")["arms"]["both"]["examples"] == 120
    )


def test_three_digit_confirmation():
    from training.language import balanced_trial

    data = build(222, digits=3)
    assert min(r.number for r in data["final"]) >= 100
    result = balanced_trial(data, 9, steps=1, warmup=1)
    assert {arm["tokens"] for arm in result["arms"].values()} == {16 * 18}
    assert set(result["arms"]) == {"forward", "reverse", "balanced"}
