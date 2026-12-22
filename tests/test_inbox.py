from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from protocol.inbox import Inbox, sign
from tests.test_protocol import pkg, p, key
from storage import Vault
from miner import submit


def test_signed_admission_is_atomic_and_durable(tmp_path):
    path = tmp_path / "inbox"
    vault = Vault({})
    miner = Ed25519PrivateKey.generate()
    manifest = submit(vault, pkg)

    def open_queue():
        return Inbox(
            path, p, p.sign(key), key.public_key(), {"alice": miner.public_key()}
        )

    signed = sign(p, manifest, "alice", miner)
    q = open_queue()
    with pytest.raises(InvalidSignature):
        q.admit(replace(signed, manifest=replace(manifest, uid="x")), vault)

    def race(_):
        try:
            open_queue().admit(signed, vault)
            return 1
        except ValueError:
            return 0

    with ThreadPoolExecutor(4) as pool:
        assert sum(pool.map(race, range(8))) == 1
    assert open_queue().take() == manifest
    with pytest.raises(ValueError):
        q.admit(signed, vault)
    with pytest.raises(IndexError):
        q.take()


def test_enrollment_pinned_across_restarts(tmp_path):
    path = tmp_path / "worker"

    def init(miners):
        return Inbox(path, p, p.sign(key), key.public_key(), miners)

    k = Ed25519PrivateKey.generate().public_key()
    with pytest.raises(ValueError, match="identity"):
        init({"alice": k, "bob": k})
    init({"alice": k})
    with pytest.raises(ValueError, match="conflicting"):
        init({"alice": Ed25519PrivateKey.generate().public_key()})


def test_lease_survives_restart_and_fences_stale_worker(tmp_path):
    clock = [100]
    k = Ed25519PrivateKey.generate()

    def connect():
        return Inbox(
            tmp_path / "recover",
            p,
            p.sign(key),
            key.public_key(),
            {"alice": k.public_key()},
            clock=lambda: clock[0],
        )

    v = Vault({})
    obj = submit(v, pkg)
    q = connect()
    q.admit(sign(p, obj, "alice", k), v)
    lease = q.claim()
    with pytest.raises(IndexError):
        connect().claim()
    clock[0] += 1000
    replacement = connect().claim()
    assert replacement.manifest == obj and replacement.token != lease.token
    with pytest.raises(ValueError):
        q.complete(lease)
    connect().complete(replacement)
    assert q.stats() == {"pending": 0, "leased": 0, "done": 1, "failed": 0}
    with pytest.raises(IndexError):
        q.claim()
