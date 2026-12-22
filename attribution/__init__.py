from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from math import comb
from random import Random


def players(ids):
    ids = tuple(ids)
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("unique players required")
    return ids


def exact(ids, utility):
    ids = players(ids)
    n = len(ids)
    if n > 8:
        raise ValueError("use sampling")
    value = lru_cache(256)(utility)
    scores = {}
    for i in ids:
        score = Fraction()
        for k in range(n):
            for group in combinations([j for j in ids if j != i], k):
                s = frozenset(group)
                score += Fraction(value(s | {i}) - value(s)) / (n * comb(n - 1, k))
        scores[i] = score
    return scores


def sampled(ids, utility, trials, seed):
    if trials < 1:
        raise ValueError("trials")
    order = list(players(ids))
    scores = dict.fromkeys(order, Fraction())
    rng = Random(seed)
    for _ in range(trials):
        rng.shuffle(order)
        s = frozenset()
        last = utility(s)
        for i in order:
            s = s | {i}
            v = utility(s)
            scores[i] += Fraction(v - last) / trials
            last = v
    return scores


def leave_one_out(ids, utility):
    s = frozenset(players(ids))
    v = utility(s)
    return {i: v - utility(s - {i}) for i in s}
