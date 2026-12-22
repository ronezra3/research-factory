"""Run the public v5 study. Write one recoverable record per paired block."""
import json
from training.individual import MODELS, corpus, trial
from training.language import certify


def run():
    for block in range(16):
        data = corpus(block)
        verified = certify(data)
        if verified != 244:
            raise ValueError("incomplete Lean coverage")
        for architecture in MODELS:
            row = trial(data, block, architecture)
            print(json.dumps(dict(verified=verified, **row)), flush=True)


if __name__ == "__main__":
    run()
