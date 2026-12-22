"""Local policy enforcement after a trusted external verifier signs its verdict.
This module cannot validate a hardware quote or protect a compromised host.
"""

from dataclasses import dataclass
from hashlib import sha256
from secrets import token_hex
from time import time
from threading import Lock
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from protocol import encode
from storage import Manifest


@dataclass(frozen=True)
class Grant:
    customer: str
    manifest: Manifest
    expires: int
    mode: str

    def message(self):
        return b"rf.license.v1" + encode(self)


@dataclass(frozen=True)
class Quote:
    nonce: str
    measurement: str
    issued: int
    grant: Grant

    def message(self):
        return b"rf.verdict.v1" + encode(self)


class Broker:
    def __init__(self, vault, attester, issuer, measurement, clock=time, *, log=None):
        self.log = log
        self.vault = vault
        self.attester = attester
        self.issuer = issuer
        self.measurement = measurement
        self.clock = clock
        self.scope = sha256(
            attester.public_bytes_raw()
            + issuer.public_bytes_raw()
            + measurement.encode()
        ).digest()
        self.pending = {}
        self.lock = Lock()
        self.revoked = set()

    def challenge(self):
        with self.lock:
            now = self.clock()
            if self.log is not None:
                return self.log.challenge(self.scope, now)
            self.pending = {k: v for k, v in self.pending.items() if now - v < 60}
            if len(self.pending) >= 1000:
                raise ValueError("busy")
            nonce = token_hex(32)
            self.pending[nonce] = now
            return nonce

    def revoke(self, grant):
        with self.lock:
            if self.log is not None:
                self.log.revoke(grant)
            self.revoked.add(grant)

    def access(self, q, verdict, license_signature, proof):
        return self._authorized("download", q, verdict, license_signature, proof)

    def train(self, q, verdict, license_signature, proof):
        from training import experiment
        from protocol import decode, Unit
        from secrets import token_bytes
        from benchmarks import generate
        from verifier import verify

        data = self._authorized("train", q, verdict, license_signature, proof)
        package = decode(data)
        if not 1 <= len(package.units) <= 8:
            raise ValueError("unsupported package")
        controls = []
        for i in range(len(package.units)):
            statement = f"{i + 1} + 1 = {i + 2}"
            controls.append(Unit(f"control{i}", statement, "rfl", statement))
        bank = generate(token_bytes(32), package.epoch, 4)[1]
        verify(package.units)
        verify(controls + bank)
        result = experiment(package.units, controls, bank, 24, 8)
        return {
            "fits": len(result.costs),
            "paired_error_reduction": round(float(result.delta) / 1e6, 2),
        }

    def _authorized(self, mode, q, verdict, license_signature, proof):
        g = q.grant
        if g.mode != mode:
            raise ValueError("wrong license")
        self.attester.verify(verdict, q.message())
        self.issuer.verify(license_signature, g.message())
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(g.customer)).verify(
            proof, q.message()
        )
        with self.lock:
            now = self.clock()
            start = (
                self.pending.pop(q.nonce, None)
                if self.log is None
                else self.log.consume(self.scope, q.nonce)
            )
            if (
                start is None
                or q.measurement != self.measurement
                or not self.measurement
                or type(q.issued) is not int
                or not int(start) <= q.issued <= now < start + 60
                or type(g.expires) is not int
                or now >= g.expires
                or g in self.revoked
            ):
                raise ValueError("denied")
            if self.log is not None:
                self.log.reserve(g)
            return self.vault.read(g.manifest)


class AccessLog:
    """Per-customer dataset limits independent of grant reissue. Private DB."""

    def __init__(self, path, limit):
        import sqlite3
        from contextlib import closing

        if type(limit) is not int or limit < 1:
            raise ValueError("invalid query budget")
        self.path, self.limit = path, limit
        with closing(sqlite3.connect(path)) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS challenges(scope BLOB,nonce TEXT PRIMARY KEY,started REAL NOT NULL)"
            )
            db.execute("""CREATE TABLE IF NOT EXISTS access_log(id BLOB PRIMARY KEY,
                used INTEGER DEFAULT 0, denied INTEGER DEFAULT 0, revoked INTEGER DEFAULT 0)""")

    def challenge(self, scope, now):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "DELETE FROM challenges WHERE scope=? AND started<=?", (scope, now - 60)
            )
            if (
                db.execute(
                    "SELECT count(*) FROM challenges WHERE scope=?", (scope,)
                ).fetchone()[0]
                >= 1000
            ):
                raise ValueError("busy")
            nonce = token_hex(32)
            db.execute("INSERT INTO challenges VALUES(?,?,?)", (scope, nonce, now))
            return nonce

    def consume(self, scope, nonce):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT started FROM challenges WHERE nonce=? AND scope=?",
                (nonce, scope),
            ).fetchone()
            if row:
                db.execute(
                    "DELETE FROM challenges WHERE nonce=? AND scope=?", (nonce, scope)
                )
                return row[0]
            return None

    def _record(self, grant, revoke):
        import sqlite3
        from contextlib import closing

        uid = sha256(bytes.fromhex(grant.customer) + encode(grant.manifest)).digest()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO access_log(id) VALUES(?)", (uid,))
            if revoke:
                db.execute("UPDATE access_log SET revoked=1 WHERE id=?", (uid,))
                return
            used, blocked = db.execute(
                "SELECT used,revoked FROM access_log WHERE id=?", (uid,)
            ).fetchone()
            if blocked or used >= self.limit:
                db.execute("UPDATE access_log SET denied=denied+1 WHERE id=?", (uid,))
                db.commit()
                raise ValueError("revoked" if blocked else "query budget exhausted")
            db.execute("UPDATE access_log SET used=used+1 WHERE id=?", (uid,))

    def revoke(self, grant):
        self._record(grant, True)

    def reserve(self, grant):
        self._record(grant, False)

    def stats(self):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.path)) as db:
            used, denied = db.execute(
                "SELECT sum(used),sum(denied) FROM access_log"
            ).fetchone()
            return {"granted": used or 0, "denied": denied or 0}
