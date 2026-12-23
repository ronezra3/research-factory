"""Re-evaluate public generated text through Lean. No model needed for replay."""

from dataclasses import asdict
from pathlib import Path
import json
import sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from frontier.free import goals, arms, anchors
from frontier.tasks import submissions
from frontier.judge import accepted
from protocol import Policy
from royalties.net import effect, Removal, PackageRun, evaluate_net, message
from verifier import verify


def report(seed, records):
    if len(records) != len(arms()) or {r["arm"] for r in records} != set(arms()):
        raise ValueError("missing paired arm")
    data = {r["arm"]: r for r in records}
    rows = goals(seed)
    units = submissions()
    checked = verify(anchors() + [r.unit for r in units + rows], 120)
    unique = {}
    for r in records:
        if any(len(r[k]) != 24 for k in ("terms", "inputs", "outputs")) or any(
            not 1 <= n <= 48 for n in r["outputs"]
        ):
            raise ValueError("invalid output coverage")
        for i, term in enumerate(r["terms"]):
            unique[i, term] = None
    ok = accepted([(rows[i].unit, t) for i, t in unique])
    verdict = dict(zip(unique, ok, strict=True))
    bits = {
        name: "".join(str(int(verdict[i, t])) for i, t in enumerate(r["terms"]))
        for name, r in data.items()
    }
    stats = {}
    for name, mask in bits.items():
        stats[name] = dict(
            **asdict(effect(mask, bits["base"])),
            solved=mask.count("1"),
            mask=mask,
            by_level=[
                sum(int(m) for m, r in zip(mask, rows, strict=True) if r.level == level)
                for level in range(4)
            ],
            input_tokens=sum(data[name]["inputs"]),
            generated_tokens=sum(data[name]["outputs"]),
        )
    runs = []
    owners = {}
    parents = {}
    for name in ("research", "volume"):
        removed = []
        for i in arms()[name]:
            u = units[i].unit
            owners[u.uid] = name
            parents[u.uid] = checked[u.name].dependencies
            removed.append(
                Removal(u.uid, bits[f"without{i}"], True, False, checked[u.name].graph_matches)
            )
        runs.append(PackageRun(bits["base"], bits[name], tuple(removed)))
    policy = Policy(2, benchmark_steps=24)
    key = Ed25519PrivateKey.generate()
    sig = key.sign(message(policy, runs, parents, owners, 10000))
    evaluation = evaluate_net(
        policy, runs, sig, key.public_key(), 10000, parents, owners
    )
    return dict(
        seed=seed,
        protocol="rf.free.net.v2",
        arms=stats,
        primary=asdict(effect(bits["research"], bits["volume"])),
        units={
            r.unit.name: dict(uid=r.unit.uid, **asdict(evaluation.units[r.unit.uid]))
            for r in units[:8]
        },
        eligibility="novelty unreviewed",
        rewards=asdict(evaluation.rewards),
    )


if __name__ == "__main__":
    seed = Path(sys.argv[1]).read_text().strip()
    print(json.dumps(report(seed, [json.loads(s) for s in sys.stdin]), indent=2))
