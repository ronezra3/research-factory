from training.individual import corpus, trial


def test_local_simulation_compares_every_unit_at_equal_exposure():
    data = corpus(0)
    assert len({r.number for rows in data.values() for r in rows}) == 76
    result = trial(data, 0, "gru", warmup=1, steps=1)
    assert len(result["arms"]) == 16
    assert {a["tokens"] for a in result["arms"]} == {336}
    assert all(a["examples"] == 128 for a in result["arms"])


def test_simulation_rejects_unpaired_or_incomplete_measurements():
    import pytest
    from unit_report import summarize

    with pytest.raises(ValueError, match="blocks"):
        summarize([])
