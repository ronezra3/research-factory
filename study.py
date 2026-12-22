"""Run a public synthetic research trial. Reveal aggregate measurements only."""

from secrets import token_bytes
from benchmarks import generate
from protocol import Unit
from verifier import verify
from training import experiment


def study(secret, epoch):
    def example(name, x, y):
        s = f"{x} + {y} = {x + y}"
        return Unit(name, s, "rfl", s)

    candidates = [example("alpha", 2, 8), example("beta", 7, 3)]
    controls = [example("left", 2, 3), example("right", 4, 6)]
    dev, final = generate(secret, epoch, 8)
    verify(candidates + controls + dev + final)
    return [experiment(candidates, controls, bank, 24, 8) for bank in (dev, final)]


if __name__ == "__main__":
    for label, r in zip(("development", "holdout"), study(token_bytes(32), 1)):
        print(label, "paired MSE reduction", float(r.delta) / 1e6, "fits", len(r.costs))
