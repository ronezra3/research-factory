"""Three-digit replication on disjoint number blocks."""

from statistics import mean, stdev
import json
from math import sqrt
from training.language import build, balanced_trial, certify


def confirm():
    trials = []
    for block in range(8):
        data = build(90217, 3, block)
        if certify(data) != 360:
            raise ValueError("incomplete verification")
        trial = balanced_trial(data, 110 + block)
        if {v["tokens"] for v in trial["arms"].values()} != {23040}:
            raise ValueError("budget mismatch")
        trials.append(trial)
    counts = {
        label: [t["arms"][label]["correct"] for t in trials]
        for label in trials[0]["arms"]
    }
    diffs = [
        (b - (f + r) / 2) * 100 / 120
        for b, f, r in zip(
            counts["balanced"], counts["forward"], counts["reverse"], strict=True
        )
    ]
    delta = mean(diffs)
    width = 2.364624 * stdev(diffs) / sqrt(8)
    return dict(
        protocol="rf.proof-lm.v2",
        trials=trials,
        accuracy_pct={k: mean(v) * 100 / 120 for k, v in counts.items()},
        delta_pp=delta,
        paired_t95_pp=[delta - width, delta + width],
        lean_verified=2880,
    )


if __name__ == "__main__":
    print(json.dumps(confirm(), indent=2))
