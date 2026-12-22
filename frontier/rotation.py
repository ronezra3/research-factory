"""Paired sensitivity check, held-out numbers and cyclic action menus."""

from dataclasses import dataclass
from random import Random
from .tasks import RULES, generate, make


def fresh(old, seed):
    used = {r.number for r in generate(old)}
    numbers = Random(seed).sample(sorted(set(range(1000, 10000)) - used), 192)
    return [make(f"q{j}", n, j % 4, j // 4 % 3, j // 12) for j, n in enumerate(numbers)]


@dataclass(frozen=True)
class View:
    text: str
    label: int

    def prompt(self):
        return self.text


def rotate(row, shift):
    lines = row.prompt().splitlines()
    lines[1] = " ".join(
        f"{letter}: {RULES[(i + shift) % 4]}" for i, letter in enumerate("ABCD")
    )
    return View("\n".join(lines), (row.label - shift) % 4)


def aggregate(old, raw):
    from statistics import mean
    import re
    from .report import contrast

    rows = fresh(old, raw["seed"])
    tests = raw["results"]
    seeds = (173, 274, 375, 476)
    if len(tests) != 16 or {(r["shift"], r["init"]) for r in tests} != {
        (i, s) for i in range(4) for s in seeds
    }:
        raise ValueError("missing or repeated views")
    arms = ("base", "research", "volume", "joint", "diverse")
    if any(
        set(t["arms"]) != set(arms)
        or any(not re.fullmatch("[0-3]{192}", s) for s in t["arms"].values())
        for t in tests
    ):
        raise ValueError("incomplete predictions")
    scores = {}
    averaged = {}
    for arm in arms:

        def answers(t):
            return [
                int(int(c) == r.label)
                for c, r in zip(t["arms"][arm], rows, strict=True)
            ]

        hits = [answers(t) for t in tests]
        avg = [mean(col) for col in zip(*hits, strict=True)]
        averaged[arm] = avg

        def group(key, v):
            return mean(sum(h) for h, t in zip(hits, tests, strict=True) if t[key] == v)

        paired = [
            contrast(
                h,
                [
                    int(int(c) == r.label)
                    for c, r in zip(t["arms"]["base"], rows, strict=True)
                ],
            )
            for h, t in zip(hits, tests, strict=True)
        ]
        scores[arm] = dict(
            solved=sum(avg),
            new=mean(p["new"] for p in paired),
            lost=mean(p["lost"] for p in paired),
            net=mean(p["net"] for p in paired),
            levels=[
                sum(a for a, r in zip(avg, rows, strict=True) if r.level == i)
                for i in range(3)
            ],
            by_menu=[group("shift", i) for i in range(4)],
            by_init=[group("init", i) for i in seeds],
        )

    def compare(left, right):
        diff = contrast(averaged[left], averaged[right])
        return {k: diff[k] for k in ("pp", "paired95", "better_blocks")}

    return dict(
        arms=scores,
        primary=compare("research", "volume"),
        versus_base=compare("research", "base"),
        versus_diverse=compare("research", "diverse"),
    )
