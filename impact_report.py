"""Recompute unit-level effects from all real v1 training runs, without retraining."""

from pathlib import Path
from fractions import Fraction
import json
from attribution.impact import measure


def analyze(rows):
    if (
        len(rows) != 8
        or len({t["seed"] for t in rows}) != 8
        or len({t["reference"] for t in rows}) != 1
    ):
        raise ValueError("incomplete trial")

    def utility(seed, s):
        key = "both" if len(s) == 2 else next(iter(s), "control")
        result = rows[seed]["arms"][key]
        if result["tokens"] != 19200 or result["examples"] != 120:
            raise ValueError("unmatched arm")
        return Fraction(result["correct"] * 100, result["examples"])

    report = measure(("add", "mul"), utility, len(rows))
    for u in report.units:
        for row, score in zip(rows, u.repeats, strict=True):
            if Fraction(row["shapley"][u.uid]) * 100 / 120 != score:
                raise ValueError("attribution mismatch")
    return {
        "unit": "percentage points",
        "paired_runs": len(rows),
        "delta": float(report.delta),
        "interaction": float(report.interactions["add", "mul"]),
        "effects": {
            r.uid: {
                "shapley": float(r.shapley),
                "exact": str(r.shapley),
                "alone": float(r.alone),
                "leave_one_out": float(r.leave_one_out),
                "se": r.standard_error,
                "paired_t95": [
                    float(r.shapley) + direction * 2.364624 * r.standard_error
                    for direction in (-1, 1)
                ],
            }
            for r in report.units
        },
    }


if __name__ == "__main__":
    data = json.loads(
        Path(__file__).with_name("results").joinpath("proof-lm-v1.json").read_text()
    )
    print(
        json.dumps(
            {name: analyze(m["trials"]) for name, m in data["models"].items()}, indent=2
        )
    )
