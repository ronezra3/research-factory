"""Paired sign-flip inference by quartet. No asymptotic test of individual prompts."""

from collections import Counter
from statistics import stdev
from math import sqrt
import re


def contrast(after, before):
    if any(not re.fullmatch("[01]{192}", v) for v in (after, before)):
        raise ValueError("expected 48 complete quartets")
    diff = [int(a) - int(b) for a, b in zip(after, before, strict=True)]
    blocks = [sum(diff[i : i + 4]) for i in range(0, 192, 4)]
    null = Counter({0: 1})
    for x in blocks:
        if x:
            nxt = Counter()
            for total, count in null.items():
                nxt[total + x] += count
                nxt[total - x] += count
            null = nxt
    net = sum(blocks)
    p = sum(n for t, n in null.items() if abs(t) >= abs(net)) / sum(null.values())
    pp = 100 * net / 192
    radius = 2.011741 * 25 * stdev(blocks) / sqrt(48)
    return dict(
        gained=diff.count(1),
        lost=diff.count(-1),
        net=net,
        pp=pp,
        interval95=[pp - radius, pp + radius],
        p=p,
        informative=48 - blocks.count(0),
        wins=sum(b > 0 for b in blocks),
        losses=sum(b < 0 for b in blocks),
        strata=[sum(blocks[i::4]) for i in range(4)],
    )


def holm(pvalues):
    if len(pvalues) != 8 or not all(0 <= v <= 1 for v in pvalues.values()):
        raise ValueError("expected eight tests")
    result = {}
    last = 0
    for i, (name, p) in enumerate(sorted(pvalues.items(), key=lambda pair: pair[1])):
        last = max(last, min(1, (8 - i) * p))
        result[name] = last
    return result
