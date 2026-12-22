from protocol import Unit, Package, Policy
from protocol.inbox import Inbox, sign
from tests.test_protocol import key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from storage.disk import DiskVault
from miner import submit
from confidential_worker.pilot import run
from validator import check
from secrets import token_bytes
from royalties.rewards import evaluate


def test_proof_to_measurement_without_automatic_novelty(tmp_path):
    miner = Ed25519PrivateKey.generate()
    worker = Ed25519PrivateKey.generate()
    p = Policy(7, training_steps=12, benchmark_steps=3)
    k = token_bytes(32)
    v = DiskVault(tmp_path / "vault", k)
    q = Inbox(
        tmp_path / "jobs",
        p,
        p.sign(key),
        key.public_key(),
        {"alice": miner.public_key()},
    )
    a = Unit("alpha", "2 + 8 = 10", "rfl", "2 + 8 = 10")
    obj = submit(v, Package("alice", 7, "CC0", "Alice", (a,)))
    q.admit(sign(p, obj, "alice", miner), v)
    control = Unit("left", "2 + 3 = 5", "rfl", "2 + 3 = 5")
    result = run(
        q, DiskVault(tmp_path / "vault", k), worker, [control], token_bytes(32)
    )
    assert check(result.receipt, result.signature, worker.public_key(), p, obj)
    assert not result.entries[0].novel
    assert result.fits == 16
    assert (
        evaluate(
            p,
            result.entries,
            result.signatures,
            worker.public_key(),
            100,
            {result.entries[0].uid: ()},
            {result.entries[0].uid: "alice"},
        ).payouts
        == {}
    )
