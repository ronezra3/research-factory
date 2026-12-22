from dataclasses import replace
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from cryptography.exceptions import InvalidSignature
from miner import submit
from protocol import encode
from protocol.inbox import Inbox, sign
from storage import Vault
from tests.test_protocol import p, pkg, key


def prepare(path):
    keys = {name: Key.generate() for name in ("alice", "bob", "cara")}
    vault = Vault({})

    def connect():
        return Inbox(
            path,
            p,
            p.sign(key),
            key.public_key(),
            {name: k.public_key() for name, k in keys.items()},
        )

    q = connect()
    envelopes = []
    for i, name in enumerate(keys):
        unit = replace(pkg.units[0], name=f"example{i}")
        obj = submit(vault, replace(pkg, miner=name, units=(unit,)))
        envelopes.append(sign(p, obj, name, keys[name]))
    for s in envelopes[:2]:
        q.admit(s, vault)
    return connect, envelopes, vault


def test_close_blocks_late_admission_and_binds_every_object(tmp_path):
    connect, items, vault = prepare(tmp_path / "q")
    q = connect()
    wrong = Key.generate()
    with pytest.raises(ValueError):
        q.close(wrong)
    cutoff, sig = q.close(key)
    assert len(cutoff.members) == 2
    assert b"private" not in encode(cutoff) and b"example0" not in encode(cutoff)
    key.public_key().verify(sig, cutoff.message())
    with pytest.raises(InvalidSignature):
        key.public_key().verify(
            sig, replace(cutoff, members=cutoff.members[:1]).message()
        )
    with pytest.raises(ValueError, match="closed"):
        connect().admit(items[2], vault)
    assert connect().close(key) == (cutoff, sig)
    assert q.take() == items[0].manifest
