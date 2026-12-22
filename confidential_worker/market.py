"""Private catalog for approved manifests and external payment confirmations."""

from contextlib import closing
from dataclasses import dataclass
import json
import sqlite3
from time import time
from protocol import encode
from storage import Manifest
from confidential_worker.access import Grant


@dataclass(frozen=True)
class Product:
    sku: str
    manifest: Manifest
    price: int
    currency: str
    mode: str
    expires: int


@dataclass(frozen=True)
class Payment:
    order: str
    sku: str
    customer: str
    amount: int
    currency: str

    def message(self):
        return b"rf.payment.v1" + encode(self)


class Catalog:
    def __init__(self, path, issuer, processor, clock=time):
        self.path = path
        self.issuer = issuer
        self.processor = processor
        self.clock = clock
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS products(sku TEXT PRIMARY KEY, terms BLOB);
            CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY, receipt BLOB, signature BLOB);
            """)

    def list_product(self, product):
        if (
            not product.sku
            or type(product.price) is not int
            or product.price <= 0
            or product.mode not in ("train", "download")
            or not product.currency
            or type(product.expires) is not int
            or product.expires <= self.clock()
        ):
            raise ValueError("terms")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT INTO products VALUES (?,?)", (product.sku, encode(product))
            )

    def issue(self, payment, signature):
        self.processor.verify(signature, payment.message())
        with closing(sqlite3.connect(self.path)) as db, db:
            row = db.execute(
                "SELECT terms FROM products WHERE sku=?", (payment.sku,)
            ).fetchone()
            if not row:
                raise ValueError("unlisted")
            terms = json.loads(row[0])
            if (
                not payment.order
                or len(bytes.fromhex(payment.customer)) != 32
                or type(payment.amount) is not int
                or payment.amount != terms["price"]
                or payment.currency != terms["currency"]
                or self.clock() >= terms["expires"]
            ):
                raise ValueError("payment terms")
            grant = Grant(
                payment.customer,
                Manifest(**terms["manifest"]),
                terms["expires"],
                terms["mode"],
            )
            try:
                db.execute(
                    "INSERT INTO orders VALUES (?,?,?)",
                    (payment.order, encode(payment), signature),
                )
            except sqlite3.IntegrityError as e:
                raise ValueError("duplicate payment") from e
            return grant, self.issuer.sign(grant.message())
