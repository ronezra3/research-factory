"""Small private replay registry. Its SQLite journal contains manifest metadata only."""

from contextlib import closing
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re
import sqlite3

from protocol import validate, encode, decode
from storage import Manifest
from verifier import verify


@dataclass(frozen=True)
class Entry:
    uid: str
    classification: str
    library_match: bool
    graph_matches: bool
    dependencies: tuple
    owner: str
    corpus: str


def alpha(text):
    variables = sorted(set(re.findall(r"\b[abckmnxyz]\b", text)))
    mapping = {v: f"#{i}" for i, v in enumerate(variables)}
    return re.sub(r"\b[abckmnxyz]\b", lambda m: mapping[m[0]], text).replace(" ", "")


def namespace(manifest, units):
    ids = {
        u.name: "r"
        + sha256(b"rf.id.v1" + encode(manifest) + u.uid.encode()).hexdigest()[:60]
        for u in units
    }
    for u in units:

        def rename(m):
            return "RF." + ids.get(m[1], m[1])

        yield replace(
            u,
            name=ids[u.name],
            proof=re.sub(r"\bRF\.([a-z][A-Za-z0-9_]*)", rename, u.proof),
            dependencies=tuple(ids.get(d, d) for d in u.dependencies),
        )


class Archive:
    def __init__(self, path, vault):
        self.path = path
        self.vault = vault
        with closing(sqlite3.connect(path)) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS history(uid TEXT UNIQUE, manifest BLOB)"
            )

    def _history(self, db):
        units = []
        owners = {}
        for (raw,) in db.execute("SELECT manifest FROM history ORDER BY rowid"):
            manifest = Manifest(**json.loads(raw))
            package = decode(self.vault.read(manifest))
            for u in namespace(manifest, package.units):
                units.append(u)
                owners[u.name] = package.miner
        return units, owners

    def graph(self):
        with closing(sqlite3.connect(self.path)) as db:
            units, owners = self._history(db)
        checked = verify(units) if units else {}
        return {uid: r.dependencies for uid, r in checked.items()}, owners

    def review(self, manifest, policy):
        with closing(sqlite3.connect(self.path)) as db:
            return self._inspect(db, manifest, policy)

    def register(self, manifest, policy):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            entries = self._inspect(db, manifest, policy)
            if any(
                e.classification in {"duplicate", "alternate-proof candidate"}
                for e in entries
            ):
                raise ValueError("duplicate statement requires review")
            db.execute(
                "INSERT INTO history VALUES (?,?)", (manifest.uid, encode(manifest))
            )
            return entries

    def _inspect(self, db, manifest, policy):
        if db.execute("SELECT 1 FROM history WHERE uid=?", (manifest.uid,)).fetchone():
            raise ValueError("duplicate manifest")
        past, owners = self._history(db)
        package = decode(self.vault.read(manifest))
        ordered = validate(package, policy, owners)
        fresh = list(namespace(manifest, ordered))
        checked = verify(past + fresh, policy.seconds)
        corpus = sha256(encode_history(past)).hexdigest()
        known = {alpha(checked[u.name].canonical): alpha(u.proof) for u in past}
        entries = []
        for u in fresh:
            r = checked[u.name]
            key = alpha(r.canonical)
            if key in known:
                label = (
                    "duplicate"
                    if known[key] == alpha(u.proof)
                    else "alternate-proof candidate"
                )
            elif r.instances:
                label = "library specialization"
            elif r.library_matches:
                label = "library match"
            elif r.dependencies:
                label = "derived lemma candidate"
            else:
                label = "unreviewed theorem"
            known[key] = alpha(u.proof)
            entries.append(
                Entry(
                    u.name,
                    label,
                    bool(r.library_matches or r.instances),
                    r.graph_matches,
                    r.dependencies,
                    package.miner,
                    corpus,
                )
            )
        return entries


def encode_history(units):
    return b"rf.replay.v1/lean4.19/nat.basic/" + b"".join(
        u.name.encode() for u in units
    )
