"""Immutable, signed admission boundary. The digest includes salted commitments."""

from dataclasses import dataclass
from hashlib import sha256
from protocol import encode


def fingerprint(obj):
    return sha256(encode(obj)).hexdigest()


@dataclass(frozen=True)
class Member:
    miner: str
    object_hash: str


@dataclass(frozen=True)
class Cutoff:
    epoch: int
    policy_hash: str
    roster_hash: str
    members: tuple[Member, ...]

    def message(self):
        return b"rf.cutoff.v1" + encode(self)

    def verify(self, signature, authority, policy):
        authority.verify(signature, self.message())
        if (
            self.epoch != policy.epoch
            or self.policy_hash != sha256(policy.message()).hexdigest()
            or len({m.miner for m in self.members}) != len(self.members)
            or len({m.object_hash for m in self.members}) != len(self.members)
        ):
            raise ValueError("invalid cutoff")


@dataclass(frozen=True)
class Verdict:
    cutoff_hash: str
    object_hash: str
    verified: bool
    novel: bool
    score: int
    error: int
    graph: bool  # Signed audit metadata, not a reward multiplier.

    def message(self):
        return b"rf.verdict.epoch.v2" + encode(self)
