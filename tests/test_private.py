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


def test_revocation_and_query_budget_survive_restart(tmp_path):
    from confidential_worker.access import AccessLog
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from tests.test_protocol import pkg
    from miner import submit
    from storage import Vault

    v = Vault({})
    cust, signer, attester = [Ed25519PrivateKey.generate() for _ in range(3)]
    grant = Grant(
        cust.public_key().public_bytes_raw().hex(), submit(v, pkg), 200, "download"
    )

    def make():
        return Broker(
            v,
            attester.public_key(),
            signer.public_key(),
            "measured",
            lambda: 100,
            log=AccessLog(tmp_path / "access", limit=1),
        )

    def request(b):
        q = Quote(b.challenge(), "measured", 100, grant)
        return b.access(
            q,
            attester.sign(q.message()),
            signer.sign(grant.message()),
            cust.sign(q.message()),
        )

    assert request(make())
    with pytest.raises(ValueError, match="budget"):
        request(make())
    make().revoke(grant)
    with pytest.raises(ValueError, match="revoked"):
        request(make())
    assert make().log.stats() == {"granted": 1, "denied": 2}
