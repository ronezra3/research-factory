"""Persistent local competition release registry. No deployment or on-chain side effects."""

from contextlib import closing
import json
import sqlite3

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from protocol import encode

from .contracts import (
    Context, Release, decode_budget, decode_context, digest,
    integer, name, require,
)


class Registry:
    def __init__(self, path, netuid, authority):
        require(integer(netuid, 0, 65535), "invalid netuid")
        self.path, self.netuid, self.authority = path, netuid, authority
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS scope(id INTEGER PRIMARY KEY,netuid INTEGER,authority BLOB);
                CREATE TABLE IF NOT EXISTS releases(
                    competition TEXT,revision INTEGER,epoch INTEGER,data BLOB,signature BLOB,
                    PRIMARY KEY(competition,revision),UNIQUE(competition,epoch));
                CREATE TABLE IF NOT EXISTS contexts(
                    competition TEXT,epoch INTEGER,data BLOB,PRIMARY KEY(competition,epoch));
                CREATE TABLE IF NOT EXISTS budgets(
                    epoch INTEGER PRIMARY KEY,data BLOB,signature BLOB);
            """)
            bind = (netuid, authority.public_bytes_raw())
            db.execute("INSERT OR IGNORE INTO scope VALUES(1,?,?)", bind)
            require(db.execute("SELECT netuid,authority FROM scope WHERE id=1").fetchone() == bind,
                    "registry scope changed")

    def publish(self, release, signature):
        release.validate()
        require(release.netuid == self.netuid, "release subnet mismatch")
        self.authority.verify(signature, release.message())
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT MAX(revision),MAX(epoch) FROM releases WHERE competition=?",
                (release.competition,),
            ).fetchone()
            pinned = db.execute("SELECT MAX(epoch) FROM contexts WHERE competition=?",
                                (release.competition,)).fetchone()[0]
            # A frozen parent epoch cannot gain a new or changed contest after the budget is signed.
            frozen = db.execute("SELECT MAX(epoch) FROM budgets").fetchone()[0]
            require(release.revision == (previous[0] or 0) + 1, "nonconsecutive revision")
            require(all(n is None or release.effective_epoch > n for n in (previous[1], pinned, frozen)),
                    "release would rewrite existing history")
            db.execute("INSERT INTO releases VALUES(?,?,?,?,?)",
                       (release.competition, release.revision, release.effective_epoch,
                        encode(release), signature))
        return digest(release)

    def _release(self, db, competition, epoch):
        row = db.execute(
            "SELECT data,signature FROM releases WHERE competition=? AND epoch<=? "
            "ORDER BY epoch DESC LIMIT 1", (competition, epoch),
        ).fetchone()
        require(row is not None, "unknown competition")
        data, sig = row
        release = Release(**json.loads(data))
        release.validate()
        self.authority.verify(sig, release.message())
        require(encode(release) == data and release.netuid == self.netuid and release.competition == competition
                and release.effective_epoch <= epoch, "release record mismatch")
        return release

    def pin(self, competition, epoch, roster):
        require(name(competition) and integer(epoch), "invalid competition round")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            release = self._release(db, competition, epoch)
            require(release.enabled, "competition paused")
            context = Context(self.netuid, competition, epoch, digest(release), roster)
            context.validate()
            old = db.execute("SELECT data FROM contexts WHERE competition=? AND epoch=?",
                             (competition, epoch)).fetchone()
            if old:
                require(old[0] == encode(context), "context already pinned differently")
            else:
                require(db.execute("SELECT 1 FROM budgets WHERE epoch=?", (epoch,)).fetchone() is None,
                        "budget already frozen")
                db.execute("INSERT INTO contexts VALUES(?,?,?)",
                           (competition, epoch, encode(context)))
            return context

    def _context(self, db, competition, epoch):
        row = db.execute("SELECT data FROM contexts WHERE competition=? AND epoch=?",
                         (competition, epoch)).fetchone()
        require(row is not None, "un-pinned competition round")
        ctx = decode_context(row[0])
        require(ctx.netuid == self.netuid and ctx.competition == competition and ctx.epoch == epoch,
                "context scope mismatch")
        rel = self._release(db, competition, epoch)
        require(rel.enabled and ctx.release_sha256 == digest(rel), "release not pinned")
        return ctx, rel

    def context(self, competition, epoch):
        with closing(sqlite3.connect(self.path)) as db:
            return self._context(db, competition, epoch)

    def freeze_budget(self, budget, signature):
        budget.validate()
        self.authority.verify(signature, budget.message())
        require(budget.netuid == self.netuid, "budget subnet mismatch")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            hotkeys = {}
            uids = {}
            for competition, expected, _ in budget.allocations:
                ctx, _ = self._context(db, competition, budget.epoch)
                require(digest(ctx) == expected, "wrong pinned context")
                for uid, hotkey in ctx.roster:
                    require(hotkeys.setdefault(uid, hotkey) == hotkey
                            and uids.setdefault(hotkey, uid) == uid, "conflicting global identity")
            row = db.execute("SELECT data,signature FROM budgets WHERE epoch=?", (budget.epoch,)).fetchone()
            if row:
                require(row == (encode(budget), signature), "budget already frozen differently")
            else:
                db.execute("INSERT INTO budgets VALUES(?,?,?)", (budget.epoch, encode(budget), signature))
        return digest(budget)

    def budget(self, epoch):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT data,signature FROM budgets WHERE epoch=?", (epoch,)).fetchone()
        require(row is not None, "budget not frozen")
        plan = decode_budget(row[0])
        self.authority.verify(row[1], plan.message())
        require(plan.netuid == self.netuid and plan.epoch == epoch, "budget scope mismatch")
        return plan

    def verify_result(self, competition, epoch, result, signature):
        ctx, release = self.context(competition, epoch)
        result.validate(ctx)
        worker = Ed25519PublicKey.from_public_bytes(bytes.fromhex(release.worker_key))
        worker.verify(signature, result.message())
        return ctx
