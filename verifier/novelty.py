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
    method: str = "rf.nat.poly.v2 paired normal forms + lexical similarity"


def multiply(a, b):
    if len(a) * len(b) > 4096:
        raise ValueError("expansion budget")
    out = {}
    for i, x in a.items():
        for j, y in b.items():
            key = tuple(sorted(i + j))
            if len(key) > 32 or x.bit_length() + y.bit_length() > 512:
                raise ValueError("degree or coefficient budget")
            out[key] = out.get(key, 0) + x * y
    return out


def polynomial(node, variables):
    if isinstance(node, ast.Name) and node.id in variables:
        return {(variables[node.id],): 1}
    if (
        isinstance(node, ast.Constant)
        and type(node.value) is int
        and 0 <= node.value < 10**32
    ):
        return {(): node.value} if node.value else {}
    if not isinstance(node, ast.BinOp):
        raise ValueError("unsupported syntax")
    a = polynomial(node.left, variables)
    if (
        isinstance(node.op, ast.Pow)
        and isinstance(node.right, ast.Constant)
        and 0 <= node.right.value <= 8
    ):
        result = {(): 1}
        for _ in range(node.right.value):
            result = multiply(result, a)
        return result
    b = polynomial(node.right, variables)
    if isinstance(node.op, ast.Add):
        for k, v in b.items():
            a[k] = a.get(k, 0) + v
        return a
    if isinstance(node.op, ast.Mult):
        return multiply(a, b)
    raise ValueError("non-polynomial")


def normal(statement):
    if len(statement) > 4096 or not re.fullmatch(
        r"[0-9abckmnxyz +*^()≤<=-]+", statement
    ):
        raise ValueError("outside comparison fragment")
    text = statement.replace(" ", "").replace("<=", "≤")
    parts = re.split("([=≤<])", text)
    if len(parts) != 3:
        raise ValueError("expected one relation")
    variables = {v: i for i, v in enumerate(sorted(set(re.findall("[a-z]", text))))}
    try:
        if len(text) > 256 or "**" in text:
            raise ValueError("lexical fallback")
        sides = [
            tuple(
                sorted(
                    polynomial(
                        ast.parse(side.replace("^", "**"), mode="eval").body, variables
                    ).items()
                )
            )
            for side in parts[::2]
        ]
        if parts[1] == "=":
            sides.sort()
        return ("poly", parts[1], tuple(sides))
    except (SyntaxError, ValueError, RecursionError):
        return ("lexical", text)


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
