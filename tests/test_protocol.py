from dataclasses import replace

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from protocol import Package, Policy, Queue, Unit

key = Ed25519PrivateKey.generate()
p = Policy(42)
u = Unit("first", "1 + 1 = 2", "rfl", "one plus one")
pkg = Package("alice", 42, "CC0", "Alice", (u,))


def test_signed_epoch_admission():
    with pytest.raises(InvalidSignature):
        Queue(replace(p, epoch=43), p.sign(key), key.public_key())
    q = Queue(p, p.sign(key), key.public_key())
    q.submit(pkg)
    assert q.take() == pkg
    with pytest.raises(ValueError):
        q.submit(replace(pkg, license="CC-BY"))


@pytest.mark.parametrize(
    "bad",
    [
        replace(pkg, epoch=41),
        replace(pkg, units=()),
        replace(pkg, units=(u, u)),
        replace(pkg, license=""),
        replace(pkg, author="x" * 262144),
        replace(pkg, units=(replace(u, training="a" * 16385),)),
        replace(pkg, units=(replace(u, dependencies=("first",)),)),
        replace(pkg, units=(replace(u, dependencies=("missing",)),)),
        replace(pkg, units=tuple(replace(u, name="n" + str(i)) for i in range(9))),
        replace(pkg, units=(replace(u, inspiration=tuple(map(str, range(129)))),)),
    ],
)
def test_invalid_does_not_consume_quota(bad):
    q = Queue(p, p.sign(key), key.public_key())
    with pytest.raises(ValueError):
        q.submit(bad)
    q.submit(pkg)


def test_duplicates_across_miners_and_capacity():
    small = replace(p, capacity=1)
    q = Queue(small, small.sign(key), key.public_key())
    q.submit(pkg)
    with pytest.raises(ValueError, match="full"):
        q.submit(replace(pkg, miner="bob"))
    q.take()
    with pytest.raises(ValueError, match="duplicate"):
        q.submit(replace(pkg, miner="bob"))
