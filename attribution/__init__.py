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


def hierarchical(groups, utility, trials=128, seed=0):
    """Estimate Owen values with paired forward and reverse block permutations."""
    blocks = [list(players(group)) for group in groups.values()]
    scores = dict.fromkeys(players(i for block in blocks for i in block), Fraction())
    if trials < 1:
        raise ValueError("trials")
    rng = Random(seed)
    for _ in range(trials):
        rng.shuffle(blocks)
        for block in blocks:
            rng.shuffle(block)
        order = [i for block in blocks for i in block]
        for seq in (order, reversed(order)):
            s = frozenset()
            last = utility(s)
            for i in seq:
                s = s | {i}
                current = utility(s)
                scores[i] += Fraction(current - last) / (2 * trials)
                last = current
    return scores


def gradient_scores(gradients, validation):
    """First-order validation loss reduction per unit step."""
    from math import fsum, isfinite

    result = {
        i: fsum(x * y for x, y in zip(row, validation, strict=True))
        for i, row in gradients.items()
    }
    if not all(map(isfinite, result.values())):
        raise ValueError("nonfinite gradient")
    return result


def influence_scores(gradients, validation, diagonal):
    """Diagonal Hessian approximation. Never used as a final payout."""
    from math import isfinite

    if not all(isfinite(d) and d > 0 for d in diagonal):
        raise ValueError("positive curvature required")
    return gradient_scores(
        gradients, tuple(x / d for x, d in zip(validation, diagonal, strict=True))
    )
