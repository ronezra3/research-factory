"""Public, deterministic contracts. Private research and benchmark data stay with workers."""

from dataclasses import dataclass
from hashlib import sha256
from typing import Protocol
import json
import re

from protocol import encode


def digest(value):
    return sha256(value.message()).hexdigest()


def hash64(value):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def name(value):
    return isinstance(value, str) and bool(re.fullmatch("[a-z][a-z0-9-]{0,63}", value))


def integer(value, minimum=0, maximum=2**63 - 1):
    return type(value) is int and minimum <= value <= maximum


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


@dataclass(frozen=True)
class Release:
    """Operator-authorized immutable adapter release; image/config hashes are commitments."""

    netuid: int
    competition: str
    revision: int
    effective_epoch: int
    adapter: str
    artifact_sha256: str
    config_sha256: str
    worker_key: str
    enabled: bool = True

    def message(self):
        return b"rf.competition.release.v1|" + encode(self)

    def validate(self):
        require(
            integer(self.netuid, 0, 65535) and name(self.competition) and name(self.adapter)
            and integer(self.revision, 1) and integer(self.effective_epoch)
            and all(hash64(x) for x in (self.artifact_sha256, self.config_sha256, self.worker_key))
            and type(self.enabled) is bool,
            "invalid competition release",
        )


@dataclass(frozen=True)
class Context:
    """Immutable namespace for an individual competition round."""

    netuid: int
    competition: str
    epoch: int
    release_sha256: str
    roster: tuple[tuple[int, str], ...]

    def message(self):
        return b"rf.competition.context.v1|" + encode(self)

    def validate(self):
        require(
            integer(self.netuid, 0, 65535) and name(self.competition)
            and integer(self.epoch) and hash64(self.release_sha256)
            and type(self.roster) is tuple,
            "invalid competition context",
        )
        require(
            all(type(row) is tuple and len(row) == 2 and integer(row[0], 0, 65535)
                and isinstance(row[1], str) and 0 < len(row[1]) <= 128
                and row[1] == row[1].strip() for row in self.roster),
            "invalid roster",
        )
        require(
            self.roster == tuple(sorted(self.roster))
            and len({u for u, _ in self.roster}) == len(self.roster)
            and len({h for _, h in self.roster}) == len(self.roster),
            "duplicate or noncanonical roster",
        )

    @property
    def namespace(self):
        return f"{self.netuid}/{self.competition}/{self.epoch}/{self.release_sha256}"


@dataclass(frozen=True)
class Result:
    """Signed adapter output; nonnegative local scores, not proof of scientific validity."""

    context_sha256: str
    evidence_sha256: str
    weights: tuple[tuple[int, int], ...]

    def message(self):
        return b"rf.competition.result.v1|" + encode(self)

    def validate(self, context):
        require(
            self.context_sha256 == digest(context) and hash64(self.evidence_sha256)
            and type(self.weights) is tuple
            and all(type(row) is tuple and len(row) == 2 and integer(row[0], 0, 65535)
                    and integer(row[1]) for row in self.weights),
            "invalid competition result",
        )
        require(
            tuple(uid for uid, _ in self.weights) == tuple(uid for uid, _ in context.roster),
            "result must cover the exact frozen roster",
        )


@dataclass(frozen=True)
class Budget:
    """Explicit emission shares; no implicit allocation or cross-discipline score comparison."""

    netuid: int
    epoch: int
    # Sorted tuples of competition ID, its pinned context digest and basis points.
    allocations: tuple[tuple[str, str, int], ...]

    def message(self):
        return b"rf.competition.budget.v1|" + encode(self)

    def validate(self):
        require(
            integer(self.netuid, 0, 65535) and integer(self.epoch)
            and type(self.allocations) is tuple and len(self.allocations) > 0
            and all(type(row) is tuple and len(row) == 3 and name(row[0])
                    and hash64(row[1]) and integer(row[2], 1, 10000)
                    for row in self.allocations),
            "invalid competition budget",
        )
        require(
            tuple(sorted(self.allocations)) == self.allocations
            and len({c for c, _, _ in self.allocations}) == len(self.allocations)
            and sum(bps for _, _, bps in self.allocations) == 10000,
            "budget must be unique, canonical and total 10000 basis points",
        )


class Adapter(Protocol):
    """Implemented inside an isolated worker, never loaded from miner submissions.

    Each discipline owns its private input format, verification, benchmark, utility and
    attribution logic. Its adapter must also provide an independent evidence replay.
    The control plane does not authorize loading arbitrary code.
    """

    def evaluate(self, context: Context, configuration: bytes, private_inputs: bytes) -> tuple[Result, bytes]:
        ...

    def replay(self, context: Context, result: Result, public_evidence: bytes) -> bool:
        ...


def decode_context(data):
    obj = json.loads(data)
    obj["roster"] = tuple(tuple(row) for row in obj["roster"])
    value = Context(**obj)
    value.validate()
    require(encode(value) == data, "noncanonical context")
    return value


def decode_budget(data):
    obj = json.loads(data)
    obj["allocations"] = tuple(tuple(row) for row in obj["allocations"])
    value = Budget(**obj)
    value.validate()
    require(encode(value) == data, "noncanonical budget")
    return value
