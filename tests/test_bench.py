from benchmarks import generate
from verifier import verify


def test_rotating_verified_banks():
    a, b = generate(b"x" * 32, 1, 3)
    c, d = generate(b"x" * 32, 2, 3)
    assert a != c and b != d
    assert len(verify(a + b)) == 6
    assert len(set(u.statement for u in a + b)) == 6
