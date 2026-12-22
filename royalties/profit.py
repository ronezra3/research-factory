"""Local accrual on already authorized net profit. No transfer or charge."""

from dataclasses import dataclass
from contextlib import closing
import re
import sqlite3
from protocol import encode


@dataclass(frozen=True)
class ProfitEvent:
    order: str
    currency: str
    gross: int
    cost: int
    basis: str
    bps: int

    def message(self):
        return b"rf.profit.v1" + encode(self)

    def check(self, allocation):
        if (
            not self.order
            or not re.fullmatch("[A-Z]{3}", self.currency)
            or not re.fullmatch("[0-9a-f]{64}", self.basis)
            or any(
                type(v) is not int
                for v in (
                    self.gross,
                    self.cost,
                    self.bps,
                    allocation.reserve,
                    allocation.budget,
                )
            )
            or not 0 <= self.cost <= self.gross < 2**63
            or not 0 <= self.bps <= 10000
            or allocation.bps != self.bps
            or allocation.budget != self.gross - self.cost
            or allocation.reserve < 0
        ):
            raise ValueError("invalid profit")
        seen = set()
        for r in allocation.lines:
            pair = (r.source, r.citation)
            if (
                pair in seen
                or type(r.amount) is not int
                or r.amount < 0
                or type(r.distance) is not int
                or r.distance < 0
                or (r.distance == 0) != (r.source == r.citation)
                or not r.recipient
            ):
                raise ValueError("invalid credit")
            seen.add(pair)
        if (
            sum(r.amount for r in allocation.lines) + allocation.reserve
            != allocation.budget
        ):
            raise ValueError("unbalanced event")


def settle(event, distribution, worker):
    event.check(distribution)
    return distribution, worker.sign(
        b"rf.credit.v1" + event.message() + encode(distribution)
    )


class ProfitBook:
    def __init__(self, path, issuer, worker):
        if issuer.public_bytes_raw() == worker.public_bytes_raw():
            raise ValueError("independent roles required")
        self.path, self.issuer, self.worker = path, issuer, worker
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS sales(id TEXT PRIMARY KEY,currency TEXT,profit INTEGER,reserve INTEGER,
                    event BLOB,allocation BLOB,issuer_sig BLOB,worker_sig BLOB);
                CREATE TABLE IF NOT EXISTS lines(sale TEXT,source TEXT,citation TEXT,recipient TEXT,
                    distance INTEGER,amount INTEGER,PRIMARY KEY(sale,source,citation));
            """)

    def post(self, event, signature, receipt):
        self.issuer.verify(signature, event.message())
        allocation, sig = receipt
        self.worker.verify(sig, b"rf.credit.v1" + event.message() + encode(allocation))
        event.check(allocation)
        with closing(sqlite3.connect(self.path)) as db, db:
            try:
                db.execute(
                    "INSERT INTO sales VALUES(?,?,?,?,?,?,?,?)",
                    (
                        event.order,
                        event.currency,
                        allocation.budget,
                        allocation.reserve,
                        encode(event),
                        encode(allocation),
                        signature,
                        sig,
                    ),
                )
                db.executemany(
                    "INSERT INTO lines VALUES(?,?,?,?,?,?)",
                    [
                        (
                            event.order,
                            r.source,
                            r.citation,
                            r.recipient,
                            r.distance,
                            r.amount,
                        )
                        for r in allocation.lines
                    ],
                )
            except sqlite3.IntegrityError as e:
                raise ValueError("duplicate order or credit") from e

    def balance(self, recipient, currency):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT coalesce(sum(amount),0) FROM lines JOIN sales ON sales.id=lines.sale WHERE recipient=? AND currency=?",
                (recipient, currency),
            ).fetchone()[0]

    def reconcile(self, order):
        with closing(sqlite3.connect(self.path)) as db:
            sale = db.execute(
                "SELECT currency,profit,reserve,event,allocation,issuer_sig,worker_sig FROM sales WHERE id=?",
                (order,),
            ).fetchone()
            if not sale:
                raise KeyError(order)
            currency, profit, reserve, event, allocation, issuer_sig, worker_sig = sale
            import json
            from royalties.citations import Credit, Distribution

            self.issuer.verify(issuer_sig, b"rf.profit.v1" + event)
            self.worker.verify(
                worker_sig, b"rf.credit.v1rf.profit.v1" + event + allocation
            )
            terms = ProfitEvent(**json.loads(event))
            result = json.loads(allocation)
            result["lines"] = tuple(Credit(**row) for row in result["lines"])
            recorded = Distribution(**result)
            terms.check(recorded)
            lines = tuple(
                Credit(*r)
                for r in db.execute(
                    "SELECT source,citation,recipient,distance,amount FROM lines WHERE sale=? ORDER BY rowid",
                    (order,),
                )
            )
            if (order, currency, profit, reserve, lines) != (
                terms.order,
                terms.currency,
                recorded.budget,
                recorded.reserve,
                recorded.lines,
            ):
                raise ValueError("ledger mismatch")
            return dict(
                profit=profit,
                creator=sum(r.amount for r in lines if not r.distance),
                royalty=sum(r.amount for r in lines if r.distance),
                reserve=reserve,
            )
