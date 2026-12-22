"""Private CPU pilot. Only the signed receipt may leave the worker."""

from hashlib import sha256
from math import ceil, floor
from dataclasses import dataclass
from benchmarks import generate
from protocol import decode, encode, Receipt, validate
from royalties.rewards import Evidence, attest
from verifier import Registry, verify
from verifier.novelty import compare
from training import experiment


@dataclass(frozen=True)
class PrivateResult:
    receipt: Receipt
    signature: bytes
    entries: tuple
    signatures: tuple
    fits: int
    comparisons: tuple


def run(inbox, vault, worker, controls, secret, registry=None):
    policy = inbox.policy
    manifest = inbox.take()
    package = decode(vault.read(manifest))
    registry = registry if registry is not None else Registry()
    units = validate(package, policy, [u.name for u in registry.units])
    comparisons = tuple(
        compare(u, registry.units + units[:j], registry.corpus)
        for j, u in enumerate(units)
    )
    holdout = generate(secret, policy.epoch, min(policy.benchmark_steps, 8))[1]
    verify(list(controls) + holdout, policy.seconds)
    staged = Registry()
    staged.units = registry.units
    staged.statements = set(registry.statements)
    results = staged.accept(units, policy.seconds)
    report = experiment(units, controls, holdout, policy.training_steps, 8)
    receipt = Receipt(
        sha256(policy.message()).hexdigest(),
        sha256(encode(manifest)).hexdigest(),
        len(units),
        sum(x.bonus for x in results.values()),
        sum(bool(x.library_matches) for x in results.values()),
    )
    entries = tuple(
        Evidence(
            sha256(encode(manifest) + u.uid.encode()).hexdigest(),
            floor(report.marginals[u.uid]),
            ceil(report.standard_errors[u.uid]),
            True,
            False,
            results[u.name].bonus,
        )
        for u in units
    )
    signatures = tuple(attest(policy, r, worker) for r in entries)
    registry.units = staged.units
    registry.statements = staged.statements
    return PrivateResult(
        receipt,
        worker.sign(receipt.message()),
        entries,
        signatures,
        len(report.costs),
        comparisons,
    )
