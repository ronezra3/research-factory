"""SQLite envelope store for local workers with an externally supplied wrapping key."""

from contextlib import closing
from hashlib import sha256
from secrets import token_bytes
import sqlite3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from storage import Manifest, seal, unseal


class DiskVault:
    def __init__(self, path, key):
        self.path = path
        self.key = AESGCM(key)
        if len(key) != 32:
            raise ValueError("256 bit key required")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS objects(uid TEXT PRIMARY KEY, commitment TEXT, digest TEXT, wrapped BLOB, blob BLOB)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS guard(id INTEGER PRIMARY KEY, proof BLOB)"
            )
            db.execute(
                "INSERT OR IGNORE INTO guard VALUES(1,?)",
                (seal(self.key, b"vault", "guard"),),
            )
            self.check(db)

    def check(self, db):
        unseal(self.key, db.execute("SELECT proof FROM guard").fetchone()[0], "guard")

    def put(self, uid, data):
        if not uid:
            raise ValueError("empty id")
        dek = token_bytes(32)
        raw = token_bytes(32) + data
        blob = seal(AESGCM(dek), raw, uid)
        m = Manifest(uid, sha256(raw).hexdigest(), sha256(blob).hexdigest())
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.check(db)
            db.execute(
                "INSERT INTO objects VALUES(?,?,?,?,?)",
                (uid, m.commitment, m.digest, seal(self.key, dek, uid), blob),
            )
        return m

    def read(self, m):
        return self.open_for_release(m)[1]

    def open_for_release(self, m):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT wrapped,blob FROM objects WHERE uid=?", (m.uid,)
            ).fetchone()
        if not row or row[0] is None:
            raise KeyError("missing key")
        wrapped, blob = row
        if sha256(blob).hexdigest() != m.digest:
            raise ValueError("ciphertext mismatch")
        raw = unseal(AESGCM(unseal(self.key, wrapped, m.uid)), blob, m.uid)
        if sha256(raw).hexdigest() != m.commitment:
            raise ValueError("commitment mismatch")
        return raw[:32], raw[32:]

    def revoke(self, uid):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.check(db)
            db.execute("UPDATE objects SET wrapped=NULL WHERE uid=?", (uid,))

    def rotate(self, key):
        if len(key) != 32:
            raise ValueError("256 bit key required")
        new = AESGCM(key)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.check(db)
            for uid, wrapped in db.execute(
                "SELECT uid,wrapped FROM objects WHERE wrapped IS NOT NULL"
            ).fetchall():
                db.execute(
                    "UPDATE objects SET wrapped=? WHERE uid=?",
                    (seal(new, unseal(self.key, wrapped, uid), uid), uid),
                )
            db.execute("UPDATE guard SET proof=?", (seal(new, b"vault", "guard"),))
        self.key = new
