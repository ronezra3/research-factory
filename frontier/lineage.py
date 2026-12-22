"""Two public mathematical chains, each independent of the hidden test literals."""

from random import Random
from protocol import Unit
from frontier.free import declaration

DOMAINS = ("split", "group", "pair", "triple")
OWNERS = {
    "factor": "Ada",
    "split": "Ben",
    "group": "Cora",
    "bit": "Dina",
    "pair": "Eli",
    "triple": "Faye",
}


def library():
    return [
        Unit("factor", "a ∣ a * b", "Nat.dvd_mul_right a b", "factor"),
        Unit(
            "split",
            "a ∣ a * b + a * c",
            "by rw [← Nat.mul_add]; exact RF.factor a (b + c)",
            "common factor",
            ("factor",),
        ),
        Unit(
            "group",
            "a ∣ a * b + a * c + a * 2",
            "by rw [← Nat.mul_add a b c]; exact RF.split a (b + c) 2",
            "grouping",
            ("split",),
        ),
        Unit("bit", "words (n + 1) = words n * 2", "Nat.pow_succ 2 n", "one more bit"),
        Unit(
            "pair",
            "words (n + 2) = words n * 2 * 2",
            "by rw [RF.bit (n + 1), RF.bit n]",
            "two bits",
            ("bit",),
        ),
        Unit(
            "triple",
            "words (n + 3) = words n * 2 * 2 * 2",
            "by rw [RF.bit (n + 2), RF.pair n]",
            "three bits",
            ("bit", "pair"),
        ),
    ]


def instance(name, i, k, variant=0):
    x = ("n", "(n + m)", "(n * m)")[variant]
    dep = DOMAINS[i]
    if i < 2:
        statement = f"{x} ∣ {x} * {k} + {x} * 3" + (f" + {x} * 2" if i else "")
        args = f"{x} {k} 3"
    else:
        args = f"({x} + {k})"
        statement = f"words ({args} + {i}) = words {args}" + " * 2" * i
    proof = f"by exact RF.{dep} {args}"
    return Unit(name, statement, proof, statement + " := " + proof, (dep,))


def miners():
    return [instance(f"miner{i}", i if i < 4 else 0, 11 + i) for i in range(8)]


def tasks(seed):
    numbers = Random(seed).sample(range(100, 1000), 48)
    return [instance(f"goal{i}", i % 4, k, (i // 4) % 3) for i, k in enumerate(numbers)]


def contexts():
    result = {
        "base": [],
        "research": list(range(4)),
        "volume": list(range(4, 8)),
        "joint": list(range(8)),
    }
    for i in range(8):
        result[f"without{i}"] = [
            j for j in result["research" if i < 4 else "volume"] if j != i
        ]
    return result


def prefix(indices):
    s = "import Mathlib\n\ndef words (n : Nat) : Nat := 2 ^ n\n"
    for u in library():
        s += (
            declaration(u).replace("example", "theorem RF." + u.name)
            + " "
            + u.proof
            + "\n"
        )
    s += "\n"
    for i in indices:
        u = miners()[i]
        s += declaration(u) + " " + u.proof + "\n"
    return s
