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


def test_replay_saved_fits_and_detect_corrupted_budget():
    import json
    from pathlib import Path
    import pytest
    from unit_report import report

    data = json.loads(
        (Path(__file__).parents[1] / "results/proof-lm-v5.json").read_text()
    )
    assert report(data["trials"]) == data
    data["trials"][0]["arms"][3]["tokens"] -= 1
    with pytest.raises(ValueError, match="unmatched"):
        report(data["trials"])


def test_rotating_controls_retain_candidates_but_share_no_other_numbers():
    from replication import fresh

    seen = {r.number for i in range(16) for rows in corpus(i).values() for r in rows}
    for i in range(16):
        d = fresh(i)
        assert d.pop("candidates") == corpus(0)["candidates"]
        ids = {r.number for rows in d.values() for r in rows}
        assert len(ids) == 72 and not ids & seen
        seen.update(ids)
