from dataclasses import replace

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from confidential_worker import Worker
from miner import submit
from storage import Vault
from tests.test_protocol import key, p, pkg
from validator import check


def test_private_flow():
    vault = Vault({})
    signer = Ed25519PrivateKey.generate()
    worker = Worker(p, p.sign(key), key.public_key(), vault, signer)
    obj = submit(vault, pkg)
    worker.admit(obj)
    receipt, sig = worker.evaluate()
    assert check(receipt, sig, signer.public_key(), p, obj)
    assert receipt.verified == 1
    assert pkg.units[0].proof not in str(receipt)
    with pytest.raises(InvalidSignature):
        check(replace(receipt, verified=3), sig, signer.public_key(), p, obj)
    with pytest.raises(ValueError):
        check(receipt, sig, signer.public_key(), replace(p, epoch=99), obj)
