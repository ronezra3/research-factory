"""Public synthetic miner strategies and disjoint Lean test goals."""

from dataclasses import dataclass
from random import Random
from protocol import Unit
from verifier import verify

RULES = ("Nat.add_comm", "Nat.mul_add", "Nat.pow_succ", "Nat.le_add_right")


@dataclass(frozen=True)
class Task:
    unit: Unit
    number: int
    block: int
    level: int

    @property
    def label(self):
        indices = [
            i
            for i, r in enumerate(RULES)
            if r in self.unit.proof.replace("(", " ").split()
        ]
        if len(indices) != 1:
            raise ValueError("ambiguous reference action")
        return indices[0]

    def prompt(self):
        menu = " ".join(
            f"{letter}: {rule}" for letter, rule in zip("ABCD", RULES, strict=True)
        )
        return f"Lean 4. Choose the main lemma for this goal.\n{menu}\nGoal: {self.unit.statement}\nAnswer:"


def make(name, k, i, level, block=-1):
    x = "(n + m)" if level == 1 else "n"
    left, right, args = [
        (f"{x} + {k}", f"{k} + {x}", f"{x} {k}"),
        (f"{k} * ({x} + 2)", f"{k} * {x} + {k} * 2", f"{k} {x} 2"),
        (f"{k} ^ ({x} + 1)", f"{k} ^ {x} * {k}", f"{k} {x}"),
        (x, f"{x} + {k}", f"{x} {k}"),
    ][i]
    rel = " <= " if i == 3 else " = "
    proof = RULES[i] + " " + args
    goal = left + rel + right
    if level == 2:
        goal += " ∧ m < m + 1"
        proof = f"And.intro ({proof}) (Nat.lt_succ_self m)"
    if level == 3:
        goal = f"({left}) + 7{rel}({right}) + 7"
        proof = (
            f"Nat.add_le_add_right ({proof}) 7"
            if i == 3
            else f"congrArg (fun t => t + 7) ({proof})"
        )
    return Task(Unit(name, goal, proof, goal + " := " + proof), k, block, level)


def submissions():
    return [
        make(f"u{j}", 11 + j, j % 4 if j // 4 != 1 else 0, 3 if j < 4 else 0)
        for j in range(12)
    ]


def generate(seed):
    numbers = Random(seed).sample(range(1000, 10000), 192)
    return [make(f"q{j}", n, j % 4, j // 4 % 3, j // 12) for j, n in enumerate(numbers)]


def certify(rows):
    source = submissions()
    result = verify([r.unit for r in source], 120)
    extensions = []
    for r in rows:
        if r.level == 0:
            u = r.unit
            extensions.append(
                Unit(
                    "d" + u.name,
                    u.statement + " ∧ n < n + 1",
                    f"And.intro (RF.{u.name} n) (Nat.lt_succ_self n)",
                    "extension",
                    (u.name,),
                )
            )
    checks = verify([r.unit for r in rows] + extensions, 120)
    if len(checks) != 256 or any(not checks[u.name].graph_matches for u in extensions):
        raise ValueError("incomplete verification")
    return [
        bool(result[r.unit.name].instances or result[r.unit.name].library_matches)
        for r in source
    ]
