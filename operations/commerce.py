"""Operator-side Stripe Checkout and Connect bridge. Never trust client receipts."""

import json
import re
import sqlite3
from hashlib import sha256
from contextlib import closing
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from operations.network import NoRedirect
from confidential_worker.market import Payment
from royalties.citations import Distribution, Credit
from royalties.profit import ProfitEvent


def paid(row, session, live):
    if (
        not re.fullmatch(r"cs_(test|live)_[A-Za-z0-9]+", session)
        or row.get("id") != session
        or row.get("status") != "complete"
        or row.get("payment_status") != "paid"
        or row.get("mode") != "payment"
        or row.get("livemode") is not live
        or row.get("currency") != "usd"
    ):
        raise ValueError("unconfirmed checkout")
    meta = row["metadata"]
    charge = row["payment_intent"]["latest_charge"]
    if (
        charge["paid"] is not True
        or charge["captured"] is not True
        or charge["amount_refunded"] != 0
        or charge["disputed"] is not False
        or charge["amount_captured"] != row["amount_total"]
        or charge["currency"] != "usd"
        or not re.fullmatch("ch_[A-Za-z0-9]+", charge["id"])
    ):
        raise ValueError("ineligible charge")
    return Payment(
        session, meta["sku"], meta["customer"], row["amount_total"], "USD"
    ), charge["id"]


class Stripe:
    def __init__(self, secret, *, live=False):
        if type(live) is not bool or not secret.startswith(
            "sk_live_" if live else "sk_test_"
        ):
            raise ValueError("credential mode")
        self.secret, self.live = secret, live

    def _request(self, path, fields=None, token=None):
        headers = {"Authorization": "Bearer " + self.secret}
        if token:
            headers["Idempotency-Key"] = token
        request = Request(
            "https://api.stripe.com/v1/" + path,
            None if fields is None else urlencode(fields).encode(),
            headers,
        )
        with build_opener(NoRedirect()).open(request, timeout=15) as r:
            return json.load(r)

    def checkout(self, product, customer, return_url, request_id):
        if (
            not re.fullmatch("[a-f0-9]{64}", customer)
            or not return_url.startswith("https://")
            or product.currency != "USD"
            or not re.fullmatch("[a-f0-9]{32}", request_id)
        ):
            raise ValueError("invalid checkout")
        return self._request(
            "checkout/sessions",
            {
                "mode": "payment",
                "success_url": return_url,
                "metadata[sku]": product.sku,
                "metadata[customer]": customer,
                "line_items[0][quantity]": 1,
                "line_items[0][price_data][currency]": "usd",
                "line_items[0][price_data][unit_amount]": product.price,
                "line_items[0][price_data][product_data][name]": product.sku,
            },
            "rf-checkout-" + request_id,
        )["url"]

    def verify(self, session):
        if not re.fullmatch(r"cs_(test|live)_[A-Za-z0-9]+", session):
            raise ValueError("session")
        return paid(
            self._request(
                "checkout/sessions/"
                + session
                + "?expand%5B%5D=payment_intent.latest_charge"
            ),
            session,
            self.live,
        )

    def license(self, session, catalog, processor):
        payment, _ = self.verify(session)
        return catalog.issue(payment, processor.sign(payment.message()))

    def transfer(self, session, book, catalog, recipient, account, *, approval):
        if not re.fullmatch("acct_[A-Za-z0-9]+", account):
            raise ValueError("destination")
        payment, charge = self.verify(session)
        with closing(sqlite3.connect(catalog.path)) as db:
            receipt, sig = db.execute(
                "SELECT receipt,signature FROM orders WHERE id=?", (session,)
            ).fetchone()
            catalog.processor.verify(sig, payment.message())
            from protocol import encode

            if receipt != encode(payment):
                raise ValueError("payment mismatch")
        book.reconcile(session)
        with closing(sqlite3.connect(book.path)) as db, db:
            event, allocation, a, b = db.execute(
                "SELECT event,allocation,issuer_sig,worker_sig FROM sales WHERE id=?",
                (session,),
            ).fetchone()
            book.issuer.verify(a, b"rf.profit.v1" + event)
            book.worker.verify(b, b"rf.credit.v1rf.profit.v1" + event + allocation)
            sale = ProfitEvent(**json.loads(event))
            values = json.loads(allocation)
            values["lines"] = tuple(Credit(**line) for line in values["lines"])
            distribution = Distribution(**values)
            sale.check(distribution)
            if (sale.order, sale.currency, sale.gross) != (
                session,
                "USD",
                payment.amount,
            ):
                raise ValueError("order mismatch")
            amount = distribution.balances()[recipient]
            token = sha256(json.dumps([session, recipient]).encode()).hexdigest()
            if approval != f"{token}:{amount}:{account}":
                raise ValueError("explicit approval required")
            db.execute(
                "CREATE TABLE IF NOT EXISTS payouts(token TEXT PRIMARY KEY, destination TEXT,amount INTEGER,transfer TEXT)"
            )
            # Ambiguous failures require manual reconciliation, even after provider idempotency expiry.
            db.execute(
                "INSERT INTO payouts VALUES(?,?,?,NULL)", (token, account, amount)
            )
        out = self._request(
            "transfers",
            dict(
                amount=amount,
                currency="usd",
                destination=account,
                source_transaction=charge,
                transfer_group=session,
            ),
            token,
        )
        if (
            out["amount"],
            out["currency"],
            out["destination"],
            out["source_transaction"],
            out["livemode"],
        ) != (amount, "usd", account, charge, self.live) or not re.fullmatch(
            "tr_[A-Za-z0-9]+", out["id"]
        ):
            raise ValueError("reconcile provider response")
        with closing(sqlite3.connect(book.path)) as db, db:
            db.execute(
                "UPDATE payouts SET transfer=? WHERE token=?", (out["id"], token)
            )
        return out["id"]
