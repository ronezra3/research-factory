"""Exact coalition accounting for finite measured utility tables."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import sqrt, isqrt
from attribution import exact, players


@dataclass(frozen=True)
class UnitImpact:
    uid: str
    shapley: Fraction
    alone: Fraction
    leave_one_out: Fraction
    variance_of_mean: Fraction
    repeats: tuple[Fraction, ...]

    @property
    def standard_error(self):
        return sqrt(self.variance_of_mean)

    def conservative(self):
        # Round the two-SE penalty up to the next millionth of a utility unit.
        q = self.variance_of_mean * 4 * 10**12
        floor = isqrt(q.numerator // q.denominator)
        penalty = Fraction(floor + (floor**2 < q), 10**6)
        return max(Fraction(0), self.shapley - penalty)


@dataclass(frozen=True)
class Impact:
    units: tuple[UnitImpact, ...]
    delta: Fraction
    evaluations: int
    interactions: dict
    tables: tuple

    def weights(self):
        return {u.uid: u.conservative() for u in self.units if u.conservative() > 0}


def measure(ids, utility, repeats):
    ids = players(ids)
    if not 1 <= len(ids) <= 8 or type(repeats) is not int or repeats < 2:
        raise ValueError("invalid exact experiment")

    def avg(values):
        return sum(values, Fraction()) / repeats

    tables = []
    values = []
    for seed in range(repeats):
        table = {}

        def value(s):
            v = utility(seed, s)
            if type(v) not in (int, Fraction):
                raise ValueError("expected fixed-point or rational utility")
            table[s] = Fraction(v)
            return table[s]

        values.append(exact(ids, value))
        if len(table) != 2 ** len(ids):
            raise ArithmeticError("incomplete table")
        tables.append(table)
    full = frozenset(ids)
    empty = frozenset()
    delta = avg(t[full] - t[empty] for t in tables)
    units = []
    for uid in ids:
        samples = tuple(v[uid] for v in values)
        mean = avg(samples)
        variance = avg((v - mean) ** 2 for v in samples) / (repeats - 1)
        units.append(
            UnitImpact(
                uid,
                mean,
                avg(t[frozenset([uid])] - t[empty] for t in tables),
                avg(t[full] - t[full - {uid}] for t in tables),
                variance,
                samples,
            )
        )
    if sum(r.shapley for r in units) != delta:
        raise ArithmeticError("efficiency identity failed")
    interactions = {
        (a, b): avg(
            t[frozenset([a, b])] - t[frozenset([a])] - t[frozenset([b])] + t[empty]
            for t in tables
        )
        for a, b in combinations(ids, 2)
    }
    return Impact(
        tuple(units), delta, sum(map(len, tables)), interactions, tuple(tables)
    )


def lineage_impact(base: Impact, graph):
    """Replay a fixed-proof availability model. No search for alternative proofs."""
    from graphlib import TopologicalSorter

    needed = {}
    for unit in base.units:
        pending = [unit.uid]
        closure = set()
        while pending:
            uid = pending.pop()
            if uid in closure:
                continue
            if uid not in graph or len(closure) >= 8:
                raise ValueError("missing or oversized proof lineage")
            closure.add(uid)
            pending.extend(graph[uid])
        needed[unit.uid] = closure
    ids = sorted(set.union(*needed.values()))
    tuple(TopologicalSorter({u: graph[u] for u in ids}).static_order())

    def replay(seed, available):
        usable = frozenset(u for u, required in needed.items() if required <= available)
        return base.tables[seed][usable]

    result = measure(ids, replay, len(base.tables))
    if result.delta != base.delta:
        raise ArithmeticError("lineage replay changed total uplift")
    return result
