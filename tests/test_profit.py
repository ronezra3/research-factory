from dataclasses import replace
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from cryptography.exceptions import InvalidSignature
from royalties.profit import ProfitBook, ProfitEvent, settle
from royalties.citations import distribute
import pytest


def test_two_sales_same_epoch_and_no_replayed_profit(tmp_path):
    issuer, worker = Key.generate(), Key.generate()

    def reopen():
        return ProfitBook(
            tmp_path / "credits", issuer.public_key(), worker.public_key()
        )

    def post(event):
        distribution = distribute(
            event.gross - event.cost,
            {"n": 1},
            {"n": ("old",), "old": ()},
            {"n": "new", "old": "retired"},
        )
        receipt = settle(event, distribution, worker)
        reopen().post(event, issuer.sign(event.message()), receipt)

    a = ProfitEvent("order1", "USD", 11000, 1000, "a" * 64, 3000)
    post(a)
    post(replace(a, order="order2"))
    assert reopen().balance("retired", "USD") == 6000
    assert reopen().balance("new", "USD") == 14000
    assert reopen().balance("retired", "EUR") == 0
    assert reopen().reconcile("order1") == {
        "profit": 10000,
        "creator": 7000,
        "royalty": 3000,
        "reserve": 0,
    }
    with pytest.raises(ValueError):
        post(a)
    with pytest.raises(InvalidSignature):
        reopen().post(replace(a, cost=1), issuer.sign(a.message()), None)
    with pytest.raises(ValueError):
        post(replace(a, cost=12000))


def test_wrong_currency_in_projection_detected(tmp_path):
    import sqlite3

    a, b = Key.generate(), Key.generate()
    ledger = ProfitBook(tmp_path / "book", a.public_key(), b.public_key())
    event = ProfitEvent("invoice", "USD", 125, 25, "d" * 64, 3000)
    dist = distribute(100, {"u": 1}, {"u": ()}, {"u": "lab"})
    ledger.post(event, a.sign(event.message()), settle(event, dist, b))
    with sqlite3.connect(tmp_path / "book") as db:
        db.execute("UPDATE sales SET currency='EUR'")
    with pytest.raises(ValueError, match="ledger mismatch"):
        ledger.reconcile("invoice")
