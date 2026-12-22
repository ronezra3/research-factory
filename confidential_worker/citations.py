"""Measure unit impact under paired controls and prepare a private sales breakdown."""

from dataclasses import dataclass
from hashlib import sha256
import json
from attribution.impact import Impact, measure
from royalties.profit import settle
from types import MappingProxyType
from protocol import decode, encode, validate
from royalties.citations import distribute
from training import parse, score
from verifier import verify
from verifier.archive import namespace


@dataclass(frozen=True)
class Assessment:
    basis: str
    impact: Impact
    weights: dict
    graph: dict
    owners: dict
    bps: int

    def __post_init__(self):
        graph = {uid: tuple(edges) for uid, edges in self.graph.items()}
        for name, values in (
            ("graph", graph),
            ("owners", self.owners),
            ("weights", self.weights),
        ):
            object.__setattr__(self, name, MappingProxyType(dict(values)))

    def authorize(self, event, worker):
        if event.basis != self.basis or event.bps != self.bps:
            raise ValueError("sale differs from assessment")
        return settle(event, self.split(event.gross - event.cost), worker)

    def split(self, amount):
        return distribute(amount, self.weights, self.graph, self.owners, self.bps)


def assess(
    archive,
    manifest,
    policy,
    controls,
    holdout,
    repeats=8,
    *,
    snapshot,
    signature,
    authority,
):
    data = decode(archive.vault.read(manifest))
    graph, owners = archive.graph()
    raw = list(data.units)
    named = list(namespace(manifest, raw))
    ids = tuple(u.name for u in named)
    if not set(ids) <= graph.keys() or any(owners[i] != data.miner for i in ids):
        raise ValueError("unregistered package")
    validate(data, policy, set(graph) - set(ids))
    owners = snapshot.resolve(policy.epoch, owners, signature, authority)
    if (
        not holdout
        or len(controls) != len(raw)
        or len(holdout) > policy.benchmark_steps
        or policy.training_steps < len(raw)
    ):
        raise ValueError("budget mismatch")
    verify([*controls, *holdout], policy.seconds)
    candidate = list(map(parse, raw))
    base = list(map(parse, controls))
    hidden = list(map(parse, holdout))

    def keys(rows):
        return {tuple(sorted((a, b))) for a, b, _ in rows}

    if keys(hidden) & keys(candidate + base):
        raise ValueError("contamination")

    def utility(seed, s):
        rows = [candidate[i] if uid in s else base[i] for i, uid in enumerate(ids)]
        return score(rows, hidden, policy.training_steps, seed)

    impact = measure(ids, utility, repeats)
    eligible = impact.weights()
    weights = {
        u.name: w * (105 if set(u.dependencies) == set(graph[u.name]) else 100)
        for u in named
        if (w := eligible.get(u.name))
    }
    # Bind the private input snapshot and exact measurements to the revenue authorization.
    record = {
        "class": "rf.mse.v2",
        "snapshot": sha256(snapshot.message()).hexdigest(),
        "authority": authority.public_bytes_raw().hex(),
        "manifest": sha256(encode(manifest)).hexdigest(),
        "policy": sha256(policy.message()).hexdigest(),
        "owners": owners,
        "graph": graph,
        "controls": [u.uid for u in controls],
        "holdout": [u.uid for u in holdout],
        "units": ids,
        "tables": [
            sorted((sorted(s), str(v)) for s, v in table.items())
            for table in impact.tables
        ],
    }
    digest = sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return Assessment(digest, impact, weights, graph, owners, policy.royalty_bps)
