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
    lease = inbox.claim()
    target = registry if registry is not None else Registry()
    staged = Registry()
    staged.units = target.units
    staged.statements = set(target.statements)
    try:
        result = _evaluate(
            inbox.policy, lease.manifest, vault, worker, controls, secret, staged
        )
    except ValueError:
        inbox.complete(lease, failed=True)
        raise
    inbox.complete(lease)
    target.units = staged.units
    target.statements = staged.statements
    return result


def _evaluate(policy, manifest, vault, worker, controls, secret, registry):
    package = decode(vault.read(manifest))
    units = validate(package, policy, [u.name for u in registry.units])
    comparisons = tuple(
        compare(u, registry.units + units[:j], registry.corpus)
        for j, u in enumerate(units)
    )
    holdout = generate(secret, policy.epoch, min(policy.benchmark_steps, 8))[1]
    verify(list(controls) + holdout, policy.seconds)
    results = registry.accept(units, policy.seconds)
    report = experiment(units, controls, holdout, policy.training_steps, 8)
    receipt = Receipt(
        sha256(policy.message()).hexdigest(),
        sha256(encode(manifest)).hexdigest(),
        len(units),
        sum(x.graph_matches for x in results.values()),
        sum(bool(x.library_matches or x.instances) for x in results.values()),
    )
    entries = tuple(
        Evidence(
            sha256(encode(manifest) + u.uid.encode()).hexdigest(),
            floor(report.marginals[u.uid]),
            ceil(report.standard_errors[u.uid]),
            True,
            False,
            results[u.name].graph_matches,
        )
        for u in units
    )
    signatures = tuple(attest(policy, r, worker) for r in entries)
    return PrivateResult(
        receipt,
        worker.sign(receipt.message()),
        entries,
        signatures,
        len(report.costs),
        comparisons,
    )
