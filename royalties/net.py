"""Signed net leave-one-out rewards for the 24-goal free proof contest."""

from dataclasses import asdict, dataclass
from math import isqrt
import json
import re
from royalties import allocate
from royalties.rewards import Rewards

SCALE = 1_000_000


@dataclass(frozen=True)
class Removal:
    uid: str
    solved: str
    verified: bool
    novel: bool
    graph: bool


@dataclass(frozen=True)
class PackageRun:
    baseline: str
    full: str
    removed: tuple[Removal, ...]


@dataclass(frozen=True)
class Effect:
    gained: int
    lost: int
    net: int
    lower_micro: int


@dataclass(frozen=True)
class Settlement:
    rewards: Rewards
    units: dict[str, Effect]
    packages: dict[str, Effect]


def message(policy, runs, parents, owners, budget):
    payload = dict(
        policy=asdict(policy),
        runs=[asdict(r) for r in runs],
        parents=parents,
        owners=owners,
        budget=budget,
    )
    return (
        b"rf.free.net.v1"
        + json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    )


def effect(after, before):
    if any(not re.fullmatch("[01]{24}", s) for s in (after, before)):
        raise ValueError("incomplete proof outcomes")
    d = [int(a) - int(b) for a, b in zip(after, before, strict=True)]
    totals = [sum(d[i : i + 4]) for i in range(0, 24, 4)]
    net = sum(d)
    # Twice the paired standard error of the six-block total, rounded up.
    numerator = 4 * SCALE**2 * (6 * sum(x * x for x in totals) - net**2)
    penalty = isqrt(numerator // 5)
    penalty += int(5 * penalty**2 < numerator)
    return Effect(d.count(1), d.count(-1), net, max(0, net * SCALE - penalty))


def evaluate_net(policy, runs, signature, worker, budget, parents, owners):
    worker.verify(signature, message(policy, runs, parents, owners, budget))
    if not runs or policy.benchmark_steps < 24:
        raise ValueError("missing benchmark")
    units = {}
    packages = {}
    weights = {}
    for run in runs:
        if (
            not 1 <= len(run.removed) <= policy.units
            or run.baseline != runs[0].baseline
        ):
            raise ValueError("unmatched benchmark")
        owner = owners[run.removed[0].uid]
        if owner in packages:
            raise ValueError("duplicate beneficiary")
        package = effect(run.full, run.baseline)
        packages[owner] = package
        raw = {}
        for r in run.removed:
            if (
                r.uid in units
                or owners[r.uid] != owner
                or any(type(x) is not bool for x in (r.verified, r.novel, r.graph))
            ):
                raise ValueError("invalid unit")
            units[r.uid] = e = effect(run.full, r.solved)
            if r.verified and r.novel and e.lower_micro:
                raw[r.uid] = e.lower_micro * (105 if r.graph else 100) // 100
        total = sum(raw.values())
        cap = min(total, package.lower_micro)
        for uid, w in raw.items():
            if amount := w * cap // total:
                weights[uid] = amount
    payouts = allocate(budget, weights, parents, owners, policy.royalty_bps)
    return Settlement(Rewards(weights, payouts, budget, policy.epoch), units, packages)
