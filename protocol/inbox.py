"""Private SQLite queue. Accept only commitments signed by enrolled miners."""

from contextlib import closing
from types import MappingProxyType
from dataclasses import dataclass
from hashlib import sha256
import json
import sqlite3
import time
from secrets import token_hex

from protocol import Queue, decode, encode, validate
from storage import Manifest


@dataclass(frozen=True)
class Submission:
    manifest: Manifest
    miner: str
    signature: bytes


def message(policy, manifest, miner):
    return (
        b"rf.submit.v1|"
        + sha256(policy.message()).digest()
        + sha256(encode(manifest)).digest()
        + miner.encode()
    )


def sign(policy, manifest, miner, key):
    return Submission(manifest, miner, key.sign(message(policy, manifest, miner)))


@dataclass(frozen=True)
class Lease:
    row: int
    token: str
    manifest: Manifest


class Inbox:
    def __init__(
        self, path, policy, signature, authority, miners, known=(), *, clock=time.time
    ):
        self.clock = clock
        self.path = path
        self.policy = Queue(policy, signature, authority).policy
        self.known = tuple(known)
        self.miners = MappingProxyType(dict(miners))
        if len({k.public_bytes_raw() for k in miners.values()}) != len(miners):
            raise ValueError("one identity per key")
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS enrollments(epoch INTEGER PRIMARY KEY, digest BLOB);
            CREATE TABLE IF NOT EXISTS leases(job INTEGER PRIMARY KEY, token TEXT, expiry REAL, tries INTEGER);
            CREATE TABLE IF NOT EXISTS policies(epoch INTEGER PRIMARY KEY, digest BLOB);
            CREATE TABLE IF NOT EXISTS jobs(epoch INTEGER, miner TEXT, manifest BLOB, pending INTEGER, UNIQUE(epoch,miner));
            CREATE TABLE IF NOT EXISTS seen(epoch INTEGER, uid TEXT, UNIQUE(epoch,uid));
            CREATE TABLE IF NOT EXISTS attempts(epoch INTEGER, miner TEXT, minute INTEGER, n INTEGER, PRIMARY KEY(epoch,miner));
            """)
            snapshot = sorted(
                (name, k.public_bytes_raw().hex()) for name, k in self.miners.items()
            )
            roster = sha256(
                json.dumps(snapshot, separators=(",", ":")).encode()
            ).digest()
            db.execute(
                "INSERT OR IGNORE INTO enrollments VALUES (?,?)", (policy.epoch, roster)
            )
            if db.execute(
                "SELECT digest FROM enrollments WHERE epoch=?", (policy.epoch,)
            ).fetchone() != (roster,):
                raise ValueError("conflicting roster")
            digest = sha256(policy.message()).digest()
            db.execute(
                "INSERT OR IGNORE INTO policies VALUES (?,?)", (policy.epoch, digest)
            )
            if db.execute(
                "SELECT digest FROM policies WHERE epoch=?", (policy.epoch,)
            ).fetchone() != (digest,):
                raise ValueError("conflicting policy")

    def admit(self, s, vault):
        p = self.policy
        if s.miner not in self.miners or len(encode(s.manifest)) > 1024:
            raise ValueError("identity or envelope")
        self.miners[s.miner].verify(s.signature, message(p, s.manifest, s.miner))
        args = (p.epoch, s.miner)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                """INSERT INTO attempts VALUES (?,?,?,1)
            ON CONFLICT(epoch,miner) DO UPDATE SET n=CASE WHEN minute=excluded.minute THEN n+1 ELSE 1 END,minute=excluded.minute""",
                (*args, int(self.clock() // 60)),
            )
            if (
                db.execute(
                    "SELECT n FROM attempts WHERE epoch=? AND miner=?", args
                ).fetchone()[0]
                > 10
            ):
                raise ValueError("rate limited")
            db.commit()
            db.execute("BEGIN IMMEDIATE")
            if db.execute(
                "SELECT 1 FROM jobs WHERE epoch=? AND miner=?", args
            ).fetchone():
                raise ValueError("quota")
            if (
                db.execute(
                    "SELECT count(*) FROM jobs WHERE epoch=? AND pending=1", (p.epoch,)
                ).fetchone()[0]
                >= p.capacity
            ):
                raise ValueError("full")
            data = vault.read(s.manifest)
            if len(data) > p.size:
                raise ValueError("size")
            package = decode(data)
            if package.miner != s.miner:
                raise ValueError("identity mismatch")
            validate(package, p, self.known)
            try:
                db.executemany(
                    "INSERT INTO seen VALUES (?,?)",
                    [(p.epoch, u.uid) for u in package.units],
                )
                db.execute(
                    "INSERT INTO jobs VALUES (?,?,?,1)", (*args, encode(s.manifest))
                )
            except sqlite3.IntegrityError as e:
                raise ValueError("duplicate") from e

    def claim(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "UPDATE jobs SET pending=-1 WHERE epoch=? AND pending=1 AND rowid IN (SELECT job FROM leases WHERE expiry<=? AND tries>=3)",
                (self.policy.epoch, self.clock()),
            )
            row = db.execute(
                "SELECT rowid,manifest FROM jobs WHERE epoch=? AND pending=1 AND rowid NOT IN (SELECT job FROM leases WHERE expiry>?) ORDER BY rowid LIMIT 1",
                (self.policy.epoch, self.clock()),
            ).fetchone()
            if not row:
                raise IndexError("empty")
            token = token_hex(24)
            db.execute(
                """INSERT INTO leases VALUES(?,?,?,1)
                ON CONFLICT(job) DO UPDATE SET token=excluded.token, expiry=excluded.expiry, tries=tries+1""",
                (row[0], token, self.clock() + 4 * self.policy.seconds + 60),
            )
            return Lease(row[0], token, Manifest(**json.loads(row[1])))

    def complete(self, lease, *, failed=False):
        with closing(sqlite3.connect(self.path)) as db, db:
            changed = db.execute(
                """UPDATE jobs SET pending=? WHERE rowid=? AND epoch=? AND pending=1 AND manifest=?
            AND rowid IN (SELECT job FROM leases WHERE token=? AND expiry>?)""",
                (
                    -1 if failed else 0,
                    lease.row,
                    self.policy.epoch,
                    encode(lease.manifest),
                    lease.token,
                    self.clock(),
                ),
            )
            if changed.rowcount != 1:
                raise ValueError("expired or stale lease")
            db.execute("DELETE FROM leases WHERE job=?", (lease.row,))

    def stats(self):
        with closing(sqlite3.connect(self.path)) as db:
            counts = db.execute(
                """SELECT CASE WHEN pending=0 THEN 'done' WHEN pending=-1 THEN 'failed'
            WHEN expiry>? THEN 'leased' WHEN tries>=3 THEN 'failed' ELSE 'pending' END AS state,count(*)
            FROM jobs LEFT JOIN leases ON leases.job=jobs.rowid WHERE epoch=? GROUP BY state""",
                (self.clock(), self.policy.epoch),
            ).fetchall()
            return dict.fromkeys(("pending", "leased", "done", "failed"), 0) | dict(
                counts
            )

    def take(self):
        lease = self.claim()
        self.complete(lease)
        return lease.manifest
