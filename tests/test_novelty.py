from verifier.novelty import compare
from protocol import Unit


def test_normalized_side_comparison():
    old = Unit("old", "n + (1 + 2) = 3 + n", "rfl", "fixture")
    fresh = Unit("new", "3 + n = (n + 1) + 2", "rfl", "fixture")
    result = compare(fresh, [old], "public-v1")
    assert old.uid in result.equivalent
    assert result.corpus == "public-v1"
    assert not compare(
        Unit("other", "n + 4 = 4 + n", "rfl", "fixture"), [old], "v1"
    ).equivalent


def test_multivariate_and_relation_aware():
    from verifier.novelty import normal

    assert normal("a * (b + c) = a * b + a * c") == normal("x*y+x*z=x*(y+z)")
    assert normal("n ^ 2 = n * n") == normal("x*x=x^2")
    assert normal("m <= m + n") == normal("a ≤ a + b")
    assert normal("a <= b") != normal("a < b")
    assert normal("x - 1 = 0") != normal("x + 1 = 0")
    assert normal("a * b = b * a") != normal("a + b = b + a")
