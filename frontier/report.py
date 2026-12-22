"""Recompute aggregate statistics from public synthetic model predictions."""

import json
import re
import sys
from statistics import mean, stdev
from attribution.impact import measure
from frontier.tasks import generate, submissions, RULES


def interval(d):
    m = mean(d)
    half = 2.13145 * stdev(d) / 4
    return [m - half, m + half]


def contrast(after, base):
    if len(after) != len(base) or not after or len(after) % 16:
        raise ValueError("unpaired blocks")
    n = len(after) // 16
    diffs = [a - b for a, b in zip(after, base, strict=True)]
    pp = [100 * mean(diffs[j : j + n]) for j in range(0, len(diffs), n)]
    return dict(
        new=diffs.count(1),
        lost=diffs.count(-1),
        net=sum(diffs),
        retained=sum(after) - diffs.count(1),
        pp=mean(pp),
        paired95=interval(pp),
        better_blocks=sum(v > 0 for v in pp),
    )


def summarize(raw):
    rows = generate(raw["seed"])
    units = submissions()
    pred = raw["predictions"]
    if len(pred) != 256 or any(
        not re.fullmatch("[0-3]{192}", s) for s in [*pred, raw["control"]]
    ):
        raise ValueError("incomplete contest")

    def hits(s):
        return [int(int(c) == r.label) for c, r in zip(s, rows, strict=True)]

    tables = [hits(s) for s in pred]
    base = tables[0]
    scores = {}

    def subset(values, level):
        return [v for v, r in zip(values, rows, strict=True) if r.level == level]

    for name, group, values in [
        ("base", [], base),
        ("research", range(4), tables[15]),
        ("volume", range(4, 8), tables[240]),
        ("joint", range(8), tables[255]),
        ("diverse", range(8, 12), hits(raw["control"])),
    ]:
        tokens = sum(raw["tokens"][j] for j in group)
        delta = contrast(values, base)
        levels = [subset(values, i) for i in range(3)]
        scores[name] = dict(
            solved=sum(values),
            **delta,
            tokens=tokens,
            net_per_1000=1000 * delta["net"] / tokens if tokens else None,
            verified=len(group),
            library_hits=sum(raw["flags"][i] for i in group),
            rules=len({units[i].label for i in group}),
            levels=[sum(v) for v in levels],
            new_by_level=[
                contrast(v, subset(base, i))["new"] for i, v in enumerate(levels)
            ],
            domains={
                rule: sum(v for v, r in zip(values, rows, strict=True) if r.label == j)
                for j, rule in enumerate(RULES)
            },
            downstream_available=sum(levels[0]),
        )
    ids = [u.unit.name for u in units[:8]]

    def utility(block, players):
        mask = sum(1 << i for i, k in enumerate(ids) if k in players)
        return sum(tables[mask][12 * block : 12 * (block + 1)])

    impact = measure(ids, utility, 16)
    effects = {
        u.uid: dict(
            net_solutions=float(16 * u.shapley),
            exact=str(16 * u.shapley),
            alone=float(16 * u.alone),
            removal=float(16 * u.leave_one_out),
            paired95=interval([16 * float(x) for x in u.repeats]),
        )
        for u in impact.units
    }
    return dict(
        arms=scores,
        primary=contrast(tables[15], tables[240]),
        versus_diverse=contrast(tables[15], hits(raw["control"])),
        units=effects,
        interaction=scores["joint"]["net"]
        - scores["research"]["net"]
        - scores["volume"]["net"],
    )


if __name__ == "__main__":
    print(json.dumps(summarize(json.load(sys.stdin)), indent=2))
