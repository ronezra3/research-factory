import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from confidential_worker.access import Broker, Quote, Grant
from storage import Vault
from tests.test_protocol import pkg
from protocol import encode
from miner import submit


def test_challenge_and_license():
    attester = Ed25519PrivateKey.generate()
    customer = Ed25519PrivateKey.generate()
    license_key = Ed25519PrivateKey.generate()
    v = Vault({})
    obj = submit(v, pkg)
    clock = [100]
    b = Broker(
        v, attester.public_key(), license_key.public_key(), "approved", lambda: clock[0]
    )
    grant = Grant(customer.public_key().public_bytes_raw().hex(), obj, 120, "download")

    def request(measurement):
        q = Quote(b.challenge(), measurement, 100, grant)
        return (
            q,
            attester.sign(q.message()),
            license_key.sign(grant.message()),
            customer.sign(q.message()),
        )

    with pytest.raises(ValueError):
        b.access(*request("unknown"))
    args = request("approved")
    assert b.access(*args) == encode(pkg)
    with pytest.raises(ValueError):
        b.access(*args)
    late = request("approved")
    clock[0] = 125
    with pytest.raises(ValueError):
        b.access(*late)
