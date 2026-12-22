"""Public Transformer replication using a different matched control in each block."""

import json
from training.individual import shuffle, make_block, paired_fits
from training.language import certify
from unit_report import summarize


def fresh(block):
    if block not in range(16):
        raise ValueError("block")
    pool = shuffle()
    offset = 1096 + block * 72
    segment = pool[offset : offset + 72]
    slots = [v for pair in zip(pool[:8:2], segment[:4], strict=True) for v in pair]
    return make_block(slots + segment[4:], 0)


def run():
    trials = []
    for block in range(16):
        data = fresh(block)
        verified = certify(data)
        row = paired_fits(data, block + 16, "transformer", 200, 16)
        trials.append(dict(row, block=block, verified=verified))
    return dict(
        protocol="rf.proof-lm.v6",
        results=summarize(trials, ("transformer",)),
        trials=trials,
    )


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False))
