"""Private SQLite release state, signed snapshots and atomic offline export."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from tempfile import NamedTemporaryFile
from time import time

from protocol import encode, decode
from storage import Manifest
from release import Cohort, Freeze, verify_bundle


def serialize(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


def unpack(data):
    d = json.loads(data)
    m = d["manifest"]
    m["objects"] = tuple(Manifest(**obj) for obj in m["objects"])
    m["signers"] = tuple(m["signers"])
    return dict(
        manifest=Freeze(**m),
        signature=bytes.fromhex(d["signature"]),
        approvals={k: bytes.fromhex(v) for k, v in d["approvals"].items()},
        audit=[tuple(bytes.fromhex(s) for s in event) for event in d["audit"]],
    )


def snapshot(c):
    return dict(
        manifest=json.loads(encode(c.inventory)),
        signature=c.signature.hex(),
        approvals={k: s.hex() for k, s in c.signatures.items()},
        audit=[[s.hex() for s in entry] for entry in c.audit],
        state=c.state,
    )


def inspect_export(path, authority, signers, threshold, cohort, now):
    raw = path.read_bytes()
    d = json.loads(raw)
    if d["state"] != "PUBLISHED" or serialize(d) != raw:
        raise ValueError("invalid export")
    bundle = unpack(raw)
    bundle.update(
        packages=tuple(decode(serialize(p)) for p in d["packages"]),
        salts=tuple(bytes.fromhex(s) for s in d["salts"]),
        seal=bytes.fromhex(d["seal"]),
    )
    return verify_bundle(bundle, authority, signers, threshold, cohort, now)


class Journal:
    def __init__(self, path, authority, signers, threshold, clock=time):
        self.path, self.authority, self.signers, self.threshold, self.clock = (
            path,
            authority,
            tuple(signers),
            threshold,
            clock,
        )
        with closing(sqlite3.connect(path)) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS cohorts(name TEXT PRIMARY KEY, record BLOB, sig BLOB)"
            )

    @contextmanager
    def _edit(self, name, *, create=False, days=90):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT record,sig FROM cohorts WHERE name=?", (name,)
            ).fetchone()
            if create == bool(row):
                raise ValueError("cohort already exists or is missing")
            c = Cohort(
                name, self.authority, self.signers, self.threshold, self.clock, days
            )
            if row:
                raw, sig = row
                self.authority.public_key().verify(sig, b"rf.journal.v1" + raw)
                old = unpack(raw)
                m = old["manifest"]
                if (
                    name != m.cohort
                    or m.threshold != self.threshold
                    or m.signers != tuple(sorted(c.keys))
                ):
                    raise ValueError("cohort policy")
                c.inventory = m
                c.signature = old["signature"]
                c.signatures = old["approvals"]
                c.audit = old["audit"]
                c.state = json.loads(raw)["state"]
            yield c
            data = serialize(snapshot(c))
            db.execute(
                "INSERT OR REPLACE INTO cohorts VALUES(?,?,?)",
                (name, data, self.authority.sign(b"rf.journal.v1" + data)),
            )

    def freeze(self, name, accepted, days=90):
        with self._edit(name, create=True, days=days) as c:
            for manifest in accepted:
                c.add(manifest)
            c.close()
            c.freeze()
            return c.inventory

    def request(self, name):
        with self._edit(name) as c:
            return c.payload() if c.state == "MANUAL_APPROVAL" else c.propose()

    def approve(self, name, signature):
        with self._edit(name) as c:
            c.approve(signature)

    def export(self, name, vault, path):
        with self._edit(name) as c:
            bundle = c.publish(vault)
            verify_bundle(
                bundle,
                self.authority.public_key(),
                self.signers,
                self.threshold,
                name,
                self.clock(),
            )
            data = snapshot(c)
            data.update(
                packages=[json.loads(encode(p)) for p in bundle["packages"]],
                salts=[s.hex() for s in bundle["salts"]],
                seal=bundle["seal"].hex(),
            )
            with NamedTemporaryFile(dir=path.parent, delete=False) as f:
                try:
                    f.write(serialize(data))
                    f.flush()
                    os.fsync(f.fileno())
                    os.link(f.name, path)
                finally:
                    os.unlink(f.name)

    def freeze_decision(self, decision, votes, validators, threshold, manifests):
        """The validator set must be pinned independently of the release signers."""
        from validator.epoch import quorum
        from protocol.epoch import fingerprint

        quorum(decision, votes, validators, threshold)
        manifests = tuple(manifests)
        if tuple(sorted(map(fingerprint, manifests))) != decision.accepted:
            raise ValueError("accepted inventory mismatch")
        return self.freeze(f"epoch-{decision.epoch}", manifests)
