"""Small CPU experiment. Fixed-width operand, operand, result tokens."""

from dataclasses import dataclass
from fractions import Fraction
from random import Random
from statistics import stdev
import re
from attribution import exact


@dataclass(frozen=True)
class Report:
    delta: Fraction
    marginals: dict
    standard_errors: dict
    costs: tuple
    controls: tuple
    candidates: tuple


def parse(unit):
    m = re.fullmatch(r"([0-9]{1,2}) *\+ *([0-9]{1,2}) *= *([0-9]{1,3})", unit.training)
    if not m or unit.training != unit.statement:
        raise ValueError("unaligned training data")
    x, y, z = map(int, m.groups())
    if x + y != z:
        raise ValueError("invalid example")
    return x, y, z


def score(rows, hidden, steps, seed):
    rng = Random(seed)
    a, b = rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)
    for j in range(steps):
        x, y, z = rows[j % len(rows)]
        gradient = (a * x + b * y - z) * 0.25 / (1 + x * x + y * y)
        a -= gradient * x
        b -= gradient * y
    return -round(
        sum((a * x + b * y - z) ** 2 for x, y, z in hidden) * 1000000 / len(hidden)
    )


def experiment(units, control, holdout, steps, repeats):
    if not holdout or len(units) != len(control) or steps < len(units) or repeats < 2:
        raise ValueError("invalid experiment")
    train = list(map(parse, units))
    base = list(map(parse, control))
    hidden = list(map(parse, holdout))

    def pairs(rows):
        return {tuple(sorted((x, y))) for x, y, _ in rows}

    if pairs(train + base) & pairs(hidden):
        raise ValueError("contamination")
    ids = [u.uid for u in units]
    costs = []
    baseline = []
    candidate = []
    history = {i: [] for i in ids}
    for seed in range(repeats):

        def utility(s):
            rows = [train[j] if i in s else base[j] for j, i in enumerate(ids)]
            costs.append((steps, 3 * steps, len(hidden)))
            result = score(rows, hidden, steps, seed)
            if not s:
                baseline.append(result)
            if len(s) == len(ids):
                candidate.append(result)
            return result

        values = exact(ids, utility)
        for i in ids:
            history[i].append(values[i])
    return Report(
        Fraction(sum(candidate) - sum(baseline), repeats),
        {i: sum(h) / repeats for i, h in history.items()},
        {i: stdev(h) / repeats**0.5 for i, h in history.items()},
        tuple(costs),
        tuple(baseline),
        tuple(candidate),
    )
