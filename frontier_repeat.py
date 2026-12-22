import json
import sys
from pathlib import Path
import torch
from frontier.model import adapt, encode
from frontier.rotation import fresh, rotate
from frontier.tasks import submissions, certify


def run(path, old, seed):
    tasks = fresh(old, seed)
    flags = certify(tasks)
    views = [rotate(row, shift) for shift in range(4) for row in submissions() + tasks]
    x, z, _, _ = encode(path, views)
    torch.set_num_threads(1)
    results = []
    for shift in range(4):
        start = 204 * shift
        for init in (173, 274, 375, 476):

            def predict(mask, control=False):
                ids = (
                    list(range(4))
                    + list(range(8 if control else 4, 12 if control else 8))
                    + list(range(12, 204))
                )
                indices = [i + start for i in ids]
                y = torch.tensor([views[i].label for i in indices[:8]])
                pred = adapt(x[indices], z[indices], y, mask, init).argmax(-1)
                return "".join(map(str, ((pred + shift) % 4).tolist()))

            arms = {
                name: predict(mask)
                for name, mask in zip(
                    ("base", "research", "volume", "joint"),
                    (0, 15, 240, 255),
                    strict=True,
                )
            }
            arms["diverse"] = predict(240, True)
            results.append(dict(shift=shift, init=init, arms=arms))
    return dict(seed=seed, flags=flags, results=results)


if __name__ == "__main__":
    old = json.loads(Path("results/frontier-predictions.json").read_text())["seed"]
    print(json.dumps(run(sys.argv[1], old, Path(sys.argv[2]).read_text().strip())))
