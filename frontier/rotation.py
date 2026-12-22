"""Paired sensitivity check, held-out numbers and cyclic action menus."""

from dataclasses import dataclass
from random import Random
from .tasks import RULES, generate, make


def fresh(old, seed):
    used = {r.number for r in generate(old)}
    numbers = Random(seed).sample(sorted(set(range(1000, 10000)) - used), 192)
    return [make(f"q{j}", n, j % 4, j // 4 % 3, j // 12) for j, n in enumerate(numbers)]


@dataclass(frozen=True)
class View:
    text: str
    label: int

    def prompt(self):
        return self.text


def rotate(row, shift):
    lines = row.prompt().splitlines()
    lines[1] = " ".join(
        f"{letter}: {RULES[(i + shift) % 4]}" for i, letter in enumerate("ABCD")
    )
    return View("\n".join(lines), (row.label - shift) % 4)
