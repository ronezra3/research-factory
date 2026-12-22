"""Run on a local checkpoint only. Retain predictions for independent aggregate replay."""

from pathlib import Path
import json
import sys
from frontier.tasks import generate, submissions, certify
from frontier.model import encode, adapt
import torch


def run(path, seed):
    units = submissions()
    tests = generate(seed)
    flags = certify(tests)
    x, logits, counts, params = encode(path, units + tests)
    torch.set_num_threads(1)

    def predict(indices, mask):
        idx = indices + list(range(12, 204))
        y = torch.tensor([units[i].label for i in indices])
        return "".join(
            map(str, adapt(x[idx], logits[idx], y, mask).argmax(-1).tolist())
        )

    preds = [predict(list(range(8)), mask) for mask in range(256)]
    control = predict(list(range(4)) + list(range(8, 12)), 240)
    return dict(
        seed=seed,
        model="Qwen2.5-Coder-0.5B",
        parameters=params,
        flags=flags,
        tokens=counts[:12],
        predictions=preds,
        control=control,
    )


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1], Path(sys.argv[2]).read_text().strip())))
