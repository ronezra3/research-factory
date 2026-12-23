"""Signed net leave-one-out rewards for paired proof contests."""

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
    graph: bool  # Signed audit metadata, not a reward multiplier.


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
        b"rf.free.net.v2"
        + json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    )


def effect(after, before):
    return _effect(after, before, 6)


def _effect(after, before, n):
    if any(len(s) != 4 * n or not re.fullmatch("[01]+", s) for s in (after, before)):
        raise ValueError("incomplete proof outcomes")
    d = [int(a) - int(b) for a, b in zip(after, before, strict=True)]
    totals = [sum(d[i : i + 4]) for i in range(0, 4 * n, 4)]
    net = sum(d)
    # Twice the paired standard error of the paired total, rounded up.
    numerator = 4 * SCALE**2 * (n * sum(x * x for x in totals) - net**2)
    penalty = isqrt(numerator // (n - 1))
    penalty += int((n - 1) * penalty**2 < numerator)
    return Effect(d.count(1), d.count(-1), net, max(0, net * SCALE - penalty))


def evaluate_net(policy, runs, signature, worker, budget, parents, owners):
    worker.verify(signature, message(policy, runs, parents, owners, budget))
    if not runs or policy.benchmark_steps < 24:
        raise ValueError("missing benchmark")
    return _settle(policy, runs, budget, parents, owners, 6, None)


def tactic_message(policy, runs, parents, owners, budget):
    return b"rf.tactics.holm.v2" + message(policy, runs, parents, owners, budget)


def evaluate_tactics(policy, runs, signature, worker, budget, parents, owners):
    from frontier.inference import contrast, holm

    worker.verify(signature, tactic_message(policy, runs, parents, owners, budget))
    if (
        policy.benchmark_steps < 192
        or len(runs) != 2
        or any(len(r.removed) != 4 for r in runs)
    ):
        raise ValueError("expected full tactic contest")
    adjusted = holm(
        {r.uid: contrast(run.full, r.solved)["p"] for run in runs for r in run.removed}
    )
    return _settle(policy, runs, budget, parents, owners, 48, adjusted)


def _settle(policy, runs, budget, parents, owners, n, adjusted):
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
        package = _effect(run.full, run.baseline, n)
        packages[owner] = package
        raw = {}
        for r in run.removed:
            if (
                r.uid in units
                or owners[r.uid] != owner
                or any(type(x) is not bool for x in (r.verified, r.novel, r.graph))
            ):
                raise ValueError("invalid unit")
            units[r.uid] = e = _effect(run.full, r.solved, n)
            if (
                r.verified
                and r.novel
                and e.lower_micro
                and (adjusted is None or adjusted[r.uid] <= 0.05)
            ):
                raw[r.uid] = e.lower_micro
        total = sum(raw.values())
        cap = min(total, package.lower_micro)
        for uid, w in raw.items():
            if amount := w * cap // total:
                weights[uid] = amount
    payouts = allocate(budget, weights, parents, owners, policy.royalty_bps)
    return Settlement(Rewards(weights, payouts, budget, policy.epoch), units, packages)
