"""Experimental fixed-point scoring of worker-signed evidence."""

from dataclasses import dataclass
from contextlib import closing
from hashlib import sha256
import sqlite3
from protocol import encode
from royalties import allocate


@dataclass(frozen=True)
class Evidence:
    uid: str
    marginal: int
    error: int
    verified: bool
    novel: bool
    graph: bool  # Signed audit metadata, not a reward multiplier.


@dataclass(frozen=True)
class Rewards:
    weights: dict
    payouts: dict
    budget: int
    epoch: int


def payload(policy, record):
    return b"rf.evidence.v2" + sha256(policy.message()).digest() + encode(record)


def attest(policy, record, signer):
    return signer.sign(payload(policy, record))


def evaluate(policy, entries, signatures, worker_key, budget, parents, authors):
    weights = {}
    seen = set()
    for r, sig in zip(entries, signatures, strict=True):
        worker_key.verify(sig, payload(policy, r))
        if (
            r.uid in seen
            or r.uid not in parents
            or type(r.marginal) is not int
            or type(r.error) is not int
            or r.error < 0
            or any(type(b) is not bool for b in (r.verified, r.novel, r.graph))
        ):
            raise ValueError("invalid evidence")
        seen.add(r.uid)
        lower = r.marginal - 2 * r.error
        if r.verified and r.novel and lower > 0:
            weights[r.uid] = lower
    return Rewards(
        weights,
        allocate(budget, weights, parents, authors, policy.royalty_bps),
        budget,
        policy.epoch,
    )


class Ledger:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS epochs(epoch INTEGER PRIMARY KEY, digest TEXT);
            CREATE TABLE IF NOT EXISTS credits(epoch INTEGER, author TEXT, amount INTEGER, PRIMARY KEY(epoch,author));
            """)

    def post(self, epoch, rewards):
        if (
            type(epoch) is not int
            or epoch != rewards.epoch
            or type(rewards.budget) is not int
            or any(type(x) is not int or x < 0 for x in rewards.payouts.values())
            or sum(rewards.payouts.values()) > rewards.budget
        ):
            raise ValueError("invalid settlement")
        with closing(sqlite3.connect(self.path)) as db, db:
            try:
                db.execute(
                    "INSERT INTO epochs VALUES (?,?)",
                    (epoch, sha256(encode(rewards)).hexdigest()),
                )
                db.executemany(
                    "INSERT INTO credits VALUES (?,?,?)",
                    [(epoch, a, x) for a, x in rewards.payouts.items()],
                )
            except sqlite3.IntegrityError as e:
                raise ValueError("already posted") from e

    def balance(self, author):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT coalesce(sum(amount),0) FROM credits WHERE author=?", (author,)
            ).fetchone()[0]
