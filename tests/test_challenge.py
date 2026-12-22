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


def test_replay_archived_decisions_and_validate_seed_commitment():
    import json
    from hashlib import sha256
    from pathlib import Path
    from frontier.tactic_report import summarize, unpack
    import pytest

    root = Path(__file__).resolve().parents[1]
    records = [
        json.loads(line)
        for line in (root / "results/tactics.jsonl").read_text().splitlines()
    ]
    report = json.loads((root / "results/tactics.json").read_text())
    assert (
        sha256(report["seed"].encode()).hexdigest()
        in (root / "docs/tactics.md").read_text()
    )
    assert (
        summarize(records, {k: v["mask"] for k, v in report["arms"].items()}) == report
    )
    with pytest.raises(ValueError):
        unpack(records[:-1] + records[:1])
    assert not report["settlement"]["rewards"]["payouts"]


def test_permutation_distribution_against_full_enumeration():
    from itertools import product
    from frontier.inference import contrast

    after = "1111100011000000" + "0000" * 44
    before = "0000000000001110" + "0000" * 44
    outcomes = [
        4 * c[0] + c[1] + 2 * c[2] + 3 * c[3] for c in product((-1, 1), repeat=4)
    ]
    assert contrast(after, before)["p"] == sum(abs(t) >= 4 for t in outcomes) / 16
