def test_holdout_is_disjoint_and_roles_do_not_determine_scores():
    from frontier.tasks import generate, submissions

    rows = generate(19)
    assert len(rows) == len({r.unit.statement for r in rows}) == 192
    assert len({r.number for r in rows}) == 192
    assert not {r.unit.statement for r in rows}.intersection(
        r.unit.statement for r in submissions()
    )
    assert len(submissions()) == 12
    assert all(len({r.label for r in rows if r.block == i}) == 4 for i in range(16))


def test_simulation_keeps_holdout_out_of_training_and_baseline_unchanged():
    import torch
    from frontier.model import adapt

    x = torch.randn(16, 12)
    logits = torch.randn(16, 4)
    labels = torch.arange(8) % 4
    scores = adapt(x, logits, labels, 0)
    assert torch.equal(scores, logits[8:])
    before = adapt(x, logits, labels, 1)
    labels[3] = 0
    assert torch.equal(before, adapt(x, logits, labels, 1))
