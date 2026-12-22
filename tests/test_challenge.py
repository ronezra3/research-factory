def test_larger_frontier_balances_tasks_and_preserves_hidden_proofs():
    from frontier.challenge import tasks, demos

    rows = tasks("test")
    assert len(rows) == len({u.statement for u in rows}) == 192
    assert len(demos()) == 12
    for k in range(48):
        assert len({u.name for u in rows[k * 4 : k * 4 + 4]}) == 4
    assert not {r.statement for r in rows} & {r.statement for r in demos()}


def test_exact_block_null_and_family_correction():
    from frontier.inference import contrast, holm

    baseline = "0000" * 48
    same = contrast(baseline, baseline)
    assert same["p"] == 1 and same["net"] == 0
    x = contrast("1000" * 9 + "0000" * 39, baseline)
    assert x["p"] == 2 / 512
    assert x["informative"] == 9
    assert holm({str(i): x["p"] if i == 0 else 1 for i in range(8)})["0"] == 0.03125
    assert contrast(baseline, "1000" * 9 + "0000" * 39)["p"] == x["p"]


def test_replay_refuses_duplicate_or_missing_shards():
    import pytest
    from frontier.tactic_report import unpack

    with pytest.raises(ValueError, match="incomplete"):
        unpack([])
