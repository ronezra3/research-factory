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
