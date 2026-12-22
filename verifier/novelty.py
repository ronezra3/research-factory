"""Bounded polynomial comparison for the approved Nat fragment. Screening only."""

import ast
from dataclasses import dataclass
from difflib import SequenceMatcher
import re


@dataclass(frozen=True)
class Comparison:
    corpus: str
    equivalent: tuple
    nearest: tuple
    method: str = "rf.nat.poly.v1 paired normal forms + lexical similarity"


def polynomial(node):
    if isinstance(node, ast.Name) and node.id == "n":
        return (0, 1)
    if (
        isinstance(node, ast.Constant)
        and type(node.value) is int
        and 0 <= node.value < 10**32
    ):
        return (node.value,)
    if not isinstance(node, ast.BinOp) or not isinstance(node.op, (ast.Add, ast.Mult)):
        raise ValueError("unsupported operation")
    a, b = polynomial(node.left), polynomial(node.right)
    out = [0] * (len(a) + len(b))
    if isinstance(node.op, ast.Add):
        for seq in (a, b):
            for i, v in enumerate(seq):
                out[i] += v
    else:
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                out[i + j] += x * y
    while len(out) > 1 and not out[-1]:
        out.pop()
    return tuple(out)


def normal(statement):
    if len(statement) > 256 or not re.fullmatch("[0-9n +*()]+=[0-9n +*()]+", statement):
        raise ValueError("outside comparison fragment")
    try:
        return sorted(
            polynomial(ast.parse(side.strip(), mode="eval").body)
            for side in statement.split("=")
        )
    except SyntaxError:
        raise ValueError("invalid expression") from None


def compare(unit, corpus, label):
    target = normal(unit.statement)
    matches = []
    ranking = []
    for candidate in corpus:
        if target == normal(candidate.statement):
            matches.append(candidate.uid)
        score = SequenceMatcher(None, unit.statement, candidate.statement).ratio()
        ranking.append((score, candidate.uid))
    return Comparison(
        label, tuple(sorted(matches)), tuple(sorted(ranking, reverse=True)[:5])
    )
