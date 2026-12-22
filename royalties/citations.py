"""Private per-contribution accounting. All monetary amounts use integer minor units."""

from collections import Counter, deque, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from graphlib import TopologicalSorter


@dataclass(frozen=True)
class Credit:
    source: str
    citation: str
    recipient: str
    distance: int
    amount: int


@dataclass(frozen=True)
class Distribution:
    budget: int
    bps: int
    lines: tuple[Credit, ...]
    reserve: int

    def balances(self):
        totals = Counter()
        for line in self.lines:
            totals[line.recipient] += line.amount
        return dict(+totals)


def ancestors(root, parents):
    """Breadth first gives the shortest verified citation distance."""
    distances = {root: 0}
    pending = deque([root])
    while pending:
        child = pending.popleft()
        for cited in parents[child]:
            if cited not in distances:
                distances[cited] = distances[child] + 1
                pending.append(cited)
    del distances[root]
    return distances


def distribute(budget, weights, parents, owners, bps=3000):
    if (
        type(budget) is not int
        or budget < 0
        or type(bps) is not int
        or not 0 <= bps <= 10000
        or parents.keys() != owners.keys()
        or not weights.keys() <= owners.keys()
        or any(type(w) not in (int, Fraction) for w in weights.values())
    ):
        raise ValueError("invalid allocation inputs")
    graph = {u: tuple(edges) for u, edges in parents.items()}
    for uid in TopologicalSorter(graph).static_order():
        if uid not in graph:
            raise ValueError("missing contribution")
    total = sum(max(0, w) for w in weights.values())
    lines = []
    for uid, w in sorted(weights.items()):
        if w <= 0:
            continue
        gross = budget * w // total
        creator = owners[uid]
        distances = ancestors(uid, graph)
        groups = defaultdict(list)
        for cited in sorted(distances):
            if owners[cited] != creator:
                groups[owners[cited]].append(cited)
        pool = gross * bps // 10000 if groups else 0
        lines.append(Credit(uid, uid, creator, 0, gross - pool))
        for owner, ids in sorted(groups.items()):
            each, extra = divmod(pool // len(groups), len(ids))
            for i, cited in enumerate(ids):
                lines.append(
                    Credit(uid, cited, owner, distances[cited], each + int(i < extra))
                )
    reserve = budget - sum(line.amount for line in lines)
    if reserve < 0:
        raise ArithmeticError("budget exceeded")
    return Distribution(budget, bps, tuple(lines), reserve)


@dataclass(frozen=True)
class Beneficiaries:
    """Local registry authority asserts the canonical payee for each known alias."""

    epoch: int
    links: tuple[tuple[str, str], ...]

    def message(self):
        from protocol import encode

        return b"rf.beneficiaries.v1" + encode(self)

    def resolve(self, epoch, owners, signature, authority):
        authority.verify(signature, self.message())
        index = dict(self.links)
        if (
            type(self.epoch) is not int
            or self.epoch != epoch
            or tuple(sorted(index.items())) != self.links
            or not set(owners.values()) <= index.keys()
            or any(
                not isinstance(s, str) or not s.strip()
                for pair in self.links
                for s in pair
            )
            or any(index.get(v, v) != v for v in index.values())
        ):
            raise ValueError("invalid beneficiary snapshot")
        return {uid: index[owner] for uid, owner in owners.items()}
