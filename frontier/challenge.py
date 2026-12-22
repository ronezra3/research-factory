"""Synthetic tactic challenge. Each quartet is one paired block."""

from dataclasses import replace
from random import Random
from pathlib import Path
import json
from frontier.free import goals, anchors, declaration
from frontier.tasks import make, submissions
from protocol import Unit
from verifier import verify


def demos():
    out = []
    for i, row in enumerate(submissions()):
        rule = make("temp", row.number, row.label, 0).unit.proof
        if row.label == 3:
            proof = (
                "by "
                + ("apply Nat.add_le_add_right; " if i < 4 else "")
                + "apply Nat.le_add_right"
            )
        else:
            proof = "by rw [" + rule + "]"
        u = row.unit
        out.append(replace(u, proof=proof, training=u.statement + " := " + proof))
    return out


def tasks(seed):
    old = json.loads(
        (Path(__file__).resolve().parents[1] / "results/free.json").read_text()
    )
    used = {u.number for u in goals(old["seed"])}
    rng = Random(seed)
    numbers = rng.sample(sorted(set(range(100, 1000)) - used), 192)
    rows = []
    for b in range(48):
        level = b % 4
        suffix = rng.choice(["7", "m", "k", str(rng.randrange(2, 99))])
        outer = rng.choice(["a", "b", str(rng.randrange(2, 99))])
        for i in range(4):
            j = b * 4 + i
            core = make("raw", numbers[j], i, int(level == 1)).unit
            rel = " <= " if i == 3 else " = "
            left, right = core.statement.split(rel)
            proof = core.proof
            if level == 2:
                goal = core.statement + f" ∧ {outer} < {outer} + 1"
                proof = f"And.intro ({proof}) (Nat.lt_succ_self {outer})"
            else:
                for operand in [suffix, outer] if level == 3 else [suffix]:
                    left, right = [f"({side}) + {operand}" for side in (left, right)]
                    proof = (
                        f"Nat.add_le_add_right ({proof}) {operand}"
                        if i == 3
                        else f"congrArg (fun t => t + {operand}) ({proof})"
                    )
                goal = left + rel + right
            rows.append(Unit(f"task{j}", goal, proof, "reference"))
    return rows


def prefix(indices):
    units = demos()
    return (
        "import Mathlib\n\n"
        + "".join(declaration(u) + " by rw [" + u.proof + "]\n" for u in anchors())
        + "".join(declaration(units[i]) + " " + units[i].proof + "\n" for i in indices)
    )


def certify(seed):
    fmt = [replace(u, proof="by rw [" + u.proof + "]") for u in anchors()]
    corpus = fmt + demos() + tasks(seed)
    for i in range(0, len(corpus), 104):
        batch = corpus[i : i + 104]
        if len(verify(batch, 120)) != len(batch):
            raise RuntimeError("incomplete certification")
    return len(corpus)
