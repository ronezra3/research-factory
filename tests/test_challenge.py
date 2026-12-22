def test_larger_frontier_balances_tasks_and_preserves_hidden_proofs():
    from frontier.challenge import tasks, demos

    rows = tasks("test")
    assert len(rows) == len({u.statement for u in rows}) == 192
    assert len(demos()) == 12
    for k in range(48):
        assert len({u.name for u in rows[k * 4 : k * 4 + 4]}) == 4
    assert not {r.statement for r in rows} & {r.statement for r in demos()}
