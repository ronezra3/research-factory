"""Reproducible, public synthetic benchmark. No model download."""

import json
from statistics import mean, stdev
from math import sqrt
from hashlib import sha256
from training.language import VOCAB, build, run_trial, certify
import torch


def summarize(trials):
    if len(trials) != 8 or len({t["reference"] for t in trials}) != 1:
        raise ValueError("unmatched reference or repeat count")
    if {r["tokens"] for t in trials for r in t["arms"].values()} != {19200}:
        raise ValueError("unmatched budget")
    differences = [
        (t["arms"]["both"]["correct"] - t["arms"]["control"]["correct"]) * 100 / 120
        for t in trials
    ]
    delta = mean(differences)
    width = 2.364624 * stdev(differences) / sqrt(8)
    return dict(
        delta_pp=delta,
        paired_t95_pp=[delta - width, delta + width],
        mean_correct={
            name: mean(t["arms"][name]["correct"] for t in trials)
            for name in trials[0]["arms"]
        },
        attribution_pp={
            name: mean(t["shapley"][name] for t in trials) * 100 / 120
            for name in ("add", "mul")
        },
    )


def study():
    data = build(61027)
    result = dict(
        protocol="rf.proof-lm.v1",
        torch=str(torch.__version__),
        split_seed=61027,
        tokenizer_hash=sha256(json.dumps(VOCAB).encode()).hexdigest(),
        lean_verified=certify(data),
        models={},
    )
    for architecture in ("gru", "transformer"):
        trials = [run_trial(data, i, architecture=architecture) for i in range(8)]
        result["models"][architecture] = dict(trials=trials, summary=summarize(trials))
    return result


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
