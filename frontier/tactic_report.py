"""Score the frozen 48-block contest with no reference-answer text matching."""

import json
import sys
from frontier.challenge import tasks, demos, certify
from frontier.free import arms
from frontier.judge import accepted
from frontier.inference import contrast, holm


def unpack(records):
    required = {(a, i) for a in arms() for i in range(0, 192, 48)}
    by_key = {(r["arm"], r["start"]): r for r in records}
    if (
        len(records) != len(required)
        or set(by_key) != required
        or len({(r["seed"], r["device"]) for r in records}) != 1
    ):
        raise ValueError("incomplete or mixed contest")
    for r in records:
        if (
            any(len(r[k]) != 48 for k in ("terms", "inputs", "outputs"))
            or any(type(v) is not int or not 1 <= v <= 32 for v in r["outputs"])
            or any(type(v) is not int or v < 1 for v in r["inputs"])
            or any(not t.startswith("by ") for t in r["terms"])
        ):
            raise ValueError("invalid shard")
    return {
        name: {
            key: [v for j in range(0, 192, 48) for v in by_key[name, j][key]]
            for key in ("terms", "inputs", "outputs")
        }
        for name in arms()
    }


def check(records):
    data = unpack(records)
    seed = records[0]["seed"]
    certify(seed)
    rows = tasks(seed)
    pairs = dict.fromkeys(
        (i, t) for arm in data.values() for i, t in enumerate(arm["terms"])
    )
    results = accepted([(rows[i], t) for i, t in pairs])
    verdict = dict(zip(pairs, results, strict=True))
    masks = {
        arm: "".join("1" if verdict[i, t] else "0" for i, t in enumerate(d["terms"]))
        for arm, d in data.items()
    }
    return summarize(records, masks)


def summarize(records, masks):
    data = unpack(records)
    if masks.keys() != data.keys():
        raise ValueError("missing audit")
    scores = {}
    for name, mask in masks.items():
        blocks = [mask[i : i + 4].count("1") for i in range(0, 192, 4)]
        scores[name] = dict(
            mask=mask,
            solved=sum(blocks),
            by_type=[sum(blocks[i::4]) for i in range(4)],
            by_rule=[mask[i::4].count("1") for i in range(4)],
            inputs=sum(data[name]["inputs"]),
            outputs=sum(data[name]["outputs"]),
            vs_base=contrast(mask, masks["base"]),
        )
    units = {}
    for i, u in enumerate(demos()[:8]):
        owner = "research" if i < 4 else "volume"
        units[u.name] = dict(
            uid=u.uid, owner=owner, **contrast(masks[owner], masks[f"without{i}"])
        )
    adjusted = holm({k: v["p"] for k, v in units.items()})
    for name, u in units.items():
        u.update(holm=adjusted[name], significant=adjusted[name] <= 0.05)
    return dict(
        settlement=settle(masks),
        protocol="rf.tactics.v1",
        seed=records[0]["seed"],
        device=records[0]["device"],
        arms=scores,
        units=units,
        comparison=contrast(masks["research"], masks["volume"]),
    )


def settle(masks):
    from royalties.net import PackageRun, Removal, tactic_message, evaluate_tactics
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from protocol import Policy
    from dataclasses import asdict

    policy = Policy(3, benchmark_steps=192)
    key = Ed25519PrivateKey.generate()
    runs = []
    owners = {}
    examples = demos()
    for name in ("research", "volume"):
        group = []
        for i in arms()[name]:
            uid = examples[i].uid
            owners[uid] = name
            group.append(Removal(uid, masks[f"without{i}"], True, False, True))
        runs.append(PackageRun(masks["base"], masks[name], tuple(group)))
    graph = {u: () for u in owners}
    sig = key.sign(tactic_message(policy, runs, graph, owners, 10000))
    evaluation = evaluate_tactics(
        policy, runs, sig, key.public_key(), 10000, graph, owners
    )
    return dict(
        eligibility="novelty unreviewed",
        rewards=asdict(evaluation.rewards),
        lower_micro={k: v.lower_micro for k, v in evaluation.units.items()},
    )


if __name__ == "__main__":
    print(json.dumps(check([json.loads(s) for s in sys.stdin]), indent=2))
