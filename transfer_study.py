"""Fixed eight-block comparison for proof templates with a missing argument position."""

import json
from math import sqrt
from statistics import mean, stdev
from training.transfer import split, evaluate_block
from training.language import certify


def summary(trials, endpoint):
    if len(trials) != 8 or len({t["reference"] for t in trials}) != 8:
        raise ValueError("incomplete reference set")
    if any(a["tokens"] != 35840 for t in trials for a in t["arms"].values()):
        raise ValueError("token budget")

    def pct(row):
        return 100 * row["correct"] / row["count"]

    counts = {
        name: [pct(t["arms"][name][endpoint]) for t in trials]
        for name in ("first", "last", "balanced")
    }
    diffs = [b - (f + last) / 2 for f, last, b in zip(*counts.values(), strict=True)]
    delta = mean(diffs)
    radius = 2.364624 * stdev(diffs) / sqrt(8)
    return {
        "accuracy_pct": {k: mean(v) for k, v in counts.items()},
        "delta_pp": delta,
        "paired_t95_pp": [delta - radius, delta + radius],
    }


def study():
    trials = []
    verified = 0
    for block in range(8):
        data = split(block)
        verified += certify(data)
        trials.append(evaluate_block(data, block))
    return dict(
        protocol="rf.proof-lm.v3",
        lean_verified=verified,
        trials=trials,
        transfer=summary(trials, "transfer"),
        familiar=summary(trials, "familiar"),
    )


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
