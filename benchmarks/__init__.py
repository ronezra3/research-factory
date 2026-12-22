"""Generate disjoint private arithmetic splits for the CPU reference trial."""

import hmac
from protocol import Unit


def generate(secret, epoch, count):
    if len(secret) < 32 or not 1 <= count <= 64:
        raise ValueError("bank parameters")

    def rank(pair):
        return hmac.digest(secret, f"rf.add.v1/{epoch}/{pair}".encode(), "sha256")

    pairs = sorted(((a, b) for a in range(10, 100) for b in range(a, 100)), key=rank)
    units = []
    for i, (a, b) in enumerate(pairs[: 2 * count]):
        s = f"{a} + {b} = {a + b}"
        units.append(Unit(f"bench{i}", s, "rfl", s))
    return units[:count], units[count:]
