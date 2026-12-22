from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from confidential_worker.market import Catalog, Product, Payment
from confidential_worker.access import Broker, Quote
from protocol import Unit
from miner import submit
from storage import Vault
from tests.test_protocol import pkg
from dataclasses import replace
import pytest


def test_purchase_training_only(tmp_path):
    issuer, processor, customer, attester = [
        Ed25519PrivateKey.generate() for _ in range(4)
    ]
    vault = Vault({})
    u = Unit("item", "2 + 7 = 9", "rfl", "2 + 7 = 9")
    m = submit(vault, replace(pkg, units=(u,)))
    product = Product("addition-v1", m, 500, "USD", "train", 1000)
    catalog = Catalog(tmp_path / "sales", issuer, processor.public_key(), lambda: 10)
    catalog.list_product(product)
    payment = Payment(
        "order1",
        "addition-v1",
        customer.public_key().public_bytes_raw().hex(),
        500,
        "USD",
    )
    sig = processor.sign(payment.message())
    grant, license_sig = catalog.issue(payment, sig)
    with pytest.raises(ValueError):
        catalog.issue(payment, sig)
    broker = Broker(
        vault, attester.public_key(), issuer.public_key(), "trial", lambda: 20
    )
    quote = Quote(broker.challenge(), "trial", 20, grant)
    args = (
        quote,
        attester.sign(quote.message()),
        license_sig,
        customer.sign(quote.message()),
    )
    with pytest.raises(ValueError):
        broker.access(*args)
    report = broker.train(*args)
    assert set(report) == {"fits", "paired_error_reduction"}
    assert report["fits"] == 16
