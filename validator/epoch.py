"""Offline replay over opaque object commitments, without vault access."""

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from protocol import encode
from protocol.epoch import fingerprint


@dataclass(frozen=True)
class Decision:
    epoch: int
    cutoff_hash: str
    verdict_hash: str
    allocations: tuple[tuple[int, int], ...]
    accepted: tuple[str, ...]

    def shares(self):
        total = sum(w for _, w in self.allocations)
        return {uid: Fraction(w, total) for uid, w in self.allocations if w}

    def message(self):
        return b"rf.decision.v1" + encode(self)


def replay(policy, boundary, authority, worker, records, registration):
    cutoff, signature = boundary
    cutoff.verify(signature, authority, policy)
    context = fingerprint(cutoff)
    members = {m.object_hash: m.miner for m in cutoff.members}
    if set(registration) != set(members.values()) or len(
        set(registration.values())
    ) != len(registration):
        raise ValueError("ambiguous registration")
    if any(type(i) is not int or not 0 <= i < 65536 for i in registration.values()):
        raise ValueError("invalid uid")
    seen = {}
    allocations = []
    accepted = []
    for verdict, sig in records:
        worker.verify(sig, verdict.message())
        token = verdict.object_hash
        if token not in members or token in seen or verdict.cutoff_hash != context:
            raise ValueError("unexpected verdict")
        if (
            any(
                type(v) is not bool
                for v in (verdict.verified, verdict.novel, verdict.graph)
            )
            or type(verdict.score) is not int
            or type(verdict.error) is not int
            or verdict.error < 0
        ):
            raise ValueError("invalid evidence")
        seen[token] = fingerprint(verdict)
        weight = 0
        if verdict.verified and verdict.novel:
            accepted.append(token)
            weight = max(0, verdict.score - 2 * verdict.error) * (
                105 if verdict.graph else 100
            )
        allocations.append((registration[members[token]], weight))
    if seen.keys() != members.keys():
        raise ValueError("incomplete epoch")
    digest = sha256("".join(seen[k] for k in sorted(seen)).encode()).hexdigest()
    return Decision(
        policy.epoch,
        context,
        digest,
        tuple(sorted(allocations)),
        tuple(sorted(accepted)),
    )


def endorse(decision, key):
    return key.public_key().public_bytes_raw(), key.sign(decision.message())


def quorum(decision, votes, validators, threshold):
    trusted = {key.public_bytes_raw(): key for key in validators}
    if type(threshold) is not int or not 2 <= threshold <= len(trusted):
        raise ValueError("invalid threshold")
    seen = set()
    for name, signature in votes:
        if name not in trusted or name in seen:
            raise ValueError("unknown or duplicate validator")
        trusted[name].verify(signature, decision.message())
        seen.add(name)
    if len(seen) < threshold:
        raise ValueError("insufficient votes")
    return True
