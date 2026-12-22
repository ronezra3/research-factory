from attribution import exact, sampled, leave_one_out


def test_complements_and_negative_marginals():
    def value(s):
        return 8 * ({"a", "b"} <= s) - 3 * ("c" in s)

    assert exact("abc", value) == {"a": 4, "b": 4, "c": -3}
    assert leave_one_out("abc", value) == {"a": 8, "b": 8, "c": -3}
    approx = sampled("abc", value, 1000, 12)
    assert abs(approx["a"] - 4) < 0.4
    assert sum(approx.values()) == 5


def test_matched_compute_and_contamination():
    import pytest
    from training import experiment
    from protocol import Unit

    def example(name, x, y):
        s = f"{x} + {y} = {x + y}"
        return Unit(name, s, "rfl", s)

    a = example("one", 2, 3)
    b = example("two", 4, 2)
    controls = [example("control", 1, 1), example("other", 1, 2)]
    hidden = [example("hold", 3, 5), example("test", 5, 3)]
    r = experiment([a, b], controls, hidden, steps=12, repeats=4)
    assert sum(r.marginals.values()) == r.delta
    assert set(r.costs) == {(12, 36, 2)}
    assert len(r.costs) == 16
    with pytest.raises(ValueError, match="contamination"):
        experiment([a, b], controls, [a], 12, 4)


def test_hierarchical_and_first_order_screening():
    from attribution import hierarchical, gradient_scores, influence_scores

    scores = hierarchical(
        {"lab": ["a", "b"], "other": ["c"]},
        lambda s: 8 * ({"a", "b"} <= s) - 3 * ("c" in s),
    )
    assert scores == {"a": 4, "b": 4, "c": -3}
    gradients = {"a": (2, 1), "b": (-1, 0)}
    assert gradient_scores(gradients, (2, 0)) == {"a": 4, "b": -2}
    assert influence_scores(gradients, (2, 0), (2, 4)) == {"a": 2, "b": -1}
