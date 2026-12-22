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


def test_frontier_counts_new_solutions_separately_from_regressions():
    from frontier.report import contrast

    base = [1, 0, 0, 1] * 16
    after = [0, 1, 1, 1] * 16
    result = contrast(after, base)
    assert (result["new"], result["lost"], result["net"]) == (32, 16, 16)
    assert result["pp"] == 25


def test_rotating_lemma_menu_preserves_reference_and_fresh_numbers():
    from frontier.rotation import fresh, rotate
    from frontier.tasks import generate, RULES

    old = generate("one")
    rows = fresh("one", "two")
    assert not {r.number for r in old} & {r.number for r in rows}
    for r in rows:
        for shift in range(4):
            example = rotate(r, shift)
            assert "ABCD"[example.label] + ": " + RULES[r.label] in example.prompt()
