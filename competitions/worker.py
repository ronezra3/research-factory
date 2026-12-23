"""Adapter dispatch for an authorized local worker. Not a sandbox or attestation service."""

from hashlib import sha256

from .contracts import digest, require


def evaluate_round(registry, competition, epoch, *, adapters, configuration, private_inputs, worker):
    """Run an explicitly installed adapter for a pinned release and sign its result.

    adapters is a trusted local mapping of (adapter name, artifact digest) -> Adapter.
    An operator must independently verify the artifact and isolate the worker before
    providing any private inputs; the mapping is not a measurement of executable code.
    No user-controlled module name is imported and no shared private store is provided.
    """
    ctx, release = registry.context(competition, epoch)
    plan = registry.budget(epoch)
    require(any(c == competition and h == digest(ctx) for c, h, _ in plan.allocations),
            "competition is not in frozen budget")
    key = (release.adapter, release.artifact_sha256)
    require(key in adapters, "adapter not installed for pinned release")
    require(worker.public_key().public_bytes_raw().hex() == release.worker_key, "wrong worker identity")
    require(isinstance(configuration, bytes)
            and sha256(configuration).hexdigest() == release.config_sha256,
            "configuration differs from pinned release")
    require(isinstance(private_inputs, bytes), "expected private input bytes")
    result, public_evidence = adapters[key].evaluate(ctx, configuration, private_inputs)
    result.validate(ctx)
    require(isinstance(public_evidence, bytes)
            and sha256(public_evidence).hexdigest() == result.evidence_sha256,
            "adapter evidence mismatch")
    return result, worker.sign(result.message()), public_evidence
