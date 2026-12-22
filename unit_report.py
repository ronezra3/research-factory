"""Replay paired block results with exact Shapley and block-level uncertainty."""

import json
from fractions import Fraction
from math import isfinite
import sys
from attribution.impact import measure
from training.individual import PLAYERS, MODELS, corpus


def summarize(rows, models=MODELS):
    count = 16 * len(models)
    if len(rows) != count or len({t["reference"] for t in rows}) != count:
        raise ValueError("missing or repeated blocks")
    out = {}
    for model in models:
        trials = sorted(
            (t for t in rows if t["architecture"] == model), key=lambda t: t["block"]
        )
        if [t["block"] for t in trials] != list(range(16)):
            raise ValueError("unpaired blocks")
        for t in trials:
            if t["verified"] != 244 or [a["mask"] for a in t["arms"]] != list(
                range(16)
            ):
                raise ValueError("incomplete coverage")
            for a in t["arms"]:
                if (
                    a["tokens"] != 5376
                    or a["examples"] != 128
                    or type(a["correct"]) is not int
                    or not 0 <= a["correct"] <= 128
                    or a["forward"] + a["reverse"] != a["correct"]
                    or not isfinite(a["proof_nll"])
                    or a["proof_nll"] < 0
                ):
                    raise ValueError("unmatched measurements")
        out[model] = {
            endpoint: effects(trials, endpoint)
            for endpoint in ("accuracy_pp", "loss_reduction")
        }
    return out


def effects(trials, endpoint):
    def utility(seed, s):
        mask = sum(1 << i for i, name in enumerate(PLAYERS) if name in s)
        a = trials[seed]["arms"][mask]
        if endpoint == "accuracy_pp":
            return Fraction(100 * a["correct"], 128)
        return Fraction(-round(a["proof_nll"] * 1_000_000), 1_000_000)

    impact = measure(PLAYERS, utility, 16)
    units = {}
    for u in impact.units:
        mean = float(u.shapley)

        def interval(t):
            return [mean - t * u.standard_error, mean + t * u.standard_error]

        units[u.uid] = dict(
            mean=mean,
            exact=str(u.shapley),
            se=u.standard_error,
            t95=interval(2.13145),
            positive_blocks=sum(v > 0 for v in u.repeats),
            alone=float(u.alone),
            removal=float(u.leave_one_out),
            by_block=[float(v) for v in u.repeats],
        )
        if endpoint == "accuracy_pp":
            units[u.uid]["simultaneous95"] = interval(3.177105)
    return dict(
        delta=float(impact.delta),
        units=units,
        interactions={"+".join(k): float(v) for k, v in impact.interactions.items()},
    )


def report(rows):
    data = corpus(0)
    return dict(
        protocol="rf.proof-lm.v5",
        pairs={
            name: [data[k][i].statement for k in ("candidates", "controls")]
            for i, name in enumerate(PLAYERS)
        },
        results=summarize(rows),
        trials=rows,
    )


if __name__ == "__main__":
    print(json.dumps(report([json.loads(line) for line in sys.stdin]), allow_nan=False))
