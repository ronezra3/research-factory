import pytest
from operations.network import Node, submit, serve
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key


def test_peer(tmp_path):
    miner, validator = Key.generate(), Key.generate()
    node = Node(tmp_path / "peer", 7, [miner.public_key()], validator)
    with serve(node) as url:
        submit(url, 7, miner, "a" * 64, validator.public_key())
        with pytest.raises(ValueError):
            submit(url, 7, miner, "b" * 64, validator.public_key())


def test_refuse_plaintext():
    from operations.nitro import unwrap

    class Kms:
        def decrypt(self, **args):
            return dict(Plaintext=b"forbidden")

    with pytest.raises(ValueError):
        unwrap(
            Kms(),
            "arn:aws:kms:us-east-1:123456789012:key/abc",
            b"x" * 80,
            b"attestation",
            "a" * 64,
        )


def test_chain_abstains():
    from operations.chain import weight_intent
    from validator.epoch import Decision

    with pytest.raises(ValueError):
        weight_intent(1, Decision(1, "a", "b", ((0, 0),), ()), [], [], 2)


def test_reject_pending_sale():
    from operations.commerce import paid

    with pytest.raises(ValueError):
        paid({"status": "open"}, "cs_test_example", False)


def test_sale_and_replay(tmp_path, monkeypatch):
    import hashlib
    import json
    import sqlite3
    from operations.commerce import Stripe
    from confidential_worker.market import Catalog, Product
    from royalties.citations import distribute
    from royalties.profit import ProfitBook, ProfitEvent, settle
    from storage import Vault

    issuer, processor, worker = [Key.generate() for _ in range(3)]
    session = "cs_test_123"
    cat = Catalog(tmp_path / "store", issuer, processor.public_key(), clock=lambda: 1)
    product = Product("bundle", Vault({}).put("x", b"demo"), 12000, "USD", "train", 500)
    cat.list_product(product)
    stripe = Stripe("sk_test_fixture")
    charge = dict(
        id="ch_123",
        captured=True,
        paid=True,
        amount_refunded=0,
        disputed=False,
        amount_captured=12000,
        currency="usd",
    )
    row = dict(
        id=session,
        mode="payment",
        status="complete",
        payment_status="paid",
        livemode=False,
        amount_total=12000,
        currency="usd",
        metadata=dict(sku="bundle", customer="a" * 64),
        payment_intent=dict(latest_charge=charge),
    )

    def request(path, fields=None, token=None):
        if path == "transfers":
            return dict(**fields, livemode=False, id="tr_123")
        return row

    monkeypatch.setattr(stripe, "_request", request)
    grant, sig = stripe.license(session, cat, processor)
    issuer.public_key().verify(sig, grant.message())
    with pytest.raises(ValueError):
        stripe.license(session, cat, processor)
    book = ProfitBook(tmp_path / "ledger", issuer.public_key(), worker.public_key())
    allocation = distribute(
        10000, {"u": 1}, {"u": ["v"], "v": []}, {"u": "alice", "v": "bob"}
    )
    sale = ProfitEvent(session, "USD", 12000, 2000, "a" * 64, 3000)
    book.post(sale, issuer.sign(sale.message()), settle(sale, allocation, worker))
    token = hashlib.sha256(json.dumps([session, "bob"]).encode()).hexdigest()

    def pay():
        return stripe.transfer(
            session, book, cat, "bob", "acct_123", approval=token + ":3000:acct_123"
        )

    charge["disputed"] = True
    with pytest.raises(ValueError):
        pay()
    charge["disputed"] = False
    assert pay() == "tr_123"
    with pytest.raises(sqlite3.IntegrityError):
        pay()


def test_local_recipient():
    import os
    import hashlib
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.primitives import hashes
    from storage import seal, Manifest, AESGCM
    from operations.nitro import open_object, unwrap

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    data = os.urandom(32) + b"example"
    dek = os.urandom(32)
    blob = seal(AESGCM(dek), data, "object")
    manifest = Manifest(
        "object", hashlib.sha256(data).hexdigest(), hashlib.sha256(blob).hexdigest()
    )
    encrypted = key.public_key().encrypt(
        dek,
        padding.OAEP(
            mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None
        ),
    )

    class Client:
        def decrypt(self, **args):
            assert args["EncryptionContext"]["rf.manifest.v1"] == manifest.digest
            return dict(KeyId=args["KeyId"], CiphertextForRecipient=encrypted)

    result = unwrap(
        Client(),
        "arn:aws:kms:us-east-1:123:key/test",
        b"example",
        b"example",
        manifest.digest,
    )
    assert open_object(manifest, blob, result, key) == b"example"
    with pytest.raises(ValueError):
        open_object(manifest, blob + b"x", result, key)


def test_vote_replay():
    from validator.epoch import Decision, endorse
    from operations.chain import weight_intent

    keys = [Key.generate(), Key.generate()]
    d = Decision(7, "a", "b", ((1, 2), (3, 6)), ())
    votes = [endorse(d, k) for k in keys]
    validators = [k.public_key() for k in keys]
    assert weight_intent(1, d, votes, validators, 2).weights == [0.25, 0.75]
    with pytest.raises(ValueError):
        weight_intent(1, d, votes[:1] * 2, validators, 2)


def test_quorum_load():
    from operations.load import trial

    results = trial(5)
    assert results["receipts"] == 15 and results["conflicts_refused"] == 5
