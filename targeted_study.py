"""Post-hoc positive control with fixed v3 splits and matched training compute."""

import json
from math import sqrt
from statistics import mean, stdev
from pathlib import Path
from training.language import certify
from training.transfer import adaptation, evaluate_block, split


def study():
    prior = json.loads(
        Path(__file__).with_name("results").joinpath("proof-lm-v3.json").read_text()
    )
    new = [
        r
        for block in range(8)
        for r in adaptation(split(block), "targeted")
        if r.position == 1
    ]
    verified = certify({"new": new})
    trials = []
    for i in range(8):
        row = evaluate_block(split(i), i, labels=("balanced", "targeted"))
        old = prior["trials"][i]
        if (
            row["reference"] != old["reference"]
            or row["arms"]["balanced"] != old["arms"]["balanced"]
        ):
            raise ValueError("reference or matched control changed")
        if {a["tokens"] for a in row["arms"].values()} != {35840}:
            raise ValueError("unmatched training")
        trials.append(row)
    summary = {}
    for endpoint in ("transfer", "familiar"):

        def pct(a):
            r = a[endpoint]
            return 100 * r["correct"] / r["count"]

        delta = [
            pct(t["arms"]["targeted"]) - pct(t["arms"]["balanced"]) for t in trials
        ]
        d = mean(delta)
        radius = 2.364624 * stdev(delta) / sqrt(8)
        summary[endpoint] = dict(delta_pp=d, paired_t95_pp=[d - radius, d + radius])
    return dict(
        protocol="rf.proof-lm.v4", new_verified=verified, summary=summary, trials=trials
    )


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
