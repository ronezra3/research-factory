"""Check public model generations with the same fixed history in every context."""

import json
import sys
from frontier.lineage import library, miners, tasks, contexts
from frontier.judge import dependency_checks
from verifier import verify


def unpack(records):
    arms = {(r["model"], r["arm"]): r for r in records}
    if (
        len(arms) != len(records)
        or set(arms) != {(m, a) for m in ("smol", "coder", "math") for a in contexts()}
        or len({r["seed"] for r in records}) != 1
        or any(
            r["device"] != "mlx"
            or len(r["terms"]) != 48
            or any(not t.startswith("by ") for t in r["terms"])
            for r in records
        )
    ):
        raise ValueError("unpaired experiment")
    return arms


def audit(records):
    arms = unpack(records)
    history = library()
    goals = tasks(records[0]["seed"])
    checked = verify(history + miners() + goals, 120)
    if any(not c.graph_matches for c in checked.values()):
        raise ValueError("reference citation mismatch")
    pairs = dict.fromkeys(
        (i, t) for r in arms.values() for i, t in enumerate(r["terms"])
    )
    checks = dependency_checks([(goals[i], t) for i, t in pairs], history)
    results = dict(zip(pairs, checks, strict=True))
    return dict(
        graph={u.name: checked[u.name].dependencies for u in history},
        dependencies={
            m + "." + a: [results[i, t] for i, t in enumerate(r["terms"])]
            for (m, a), r in arms.items()
        },
    )


if __name__ == "__main__":
    print(json.dumps(audit([json.loads(s) for s in sys.stdin]), indent=2))
