"""Disposable synthetic sale. No claims of novelty, production acceptance or actual revenue."""

from tempfile import TemporaryDirectory
from pathlib import Path
from secrets import token_bytes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
import json
from benchmarks import generate
from attribution.impact import lineage_impact
from confidential_worker.citations import assess
from miner import submit
from protocol import Package, Unit, Policy
from royalties.citations import Beneficiaries
from royalties.profit import ProfitBook, ProfitEvent
from storage.disk import DiskVault
from verifier.archive import Archive


def study():
    with TemporaryDirectory(prefix="rf-citation-") as d:
        return _run(Path(d))


def _run(path):
    vault = DiskVault(path / "sealed", token_bytes(32))
    archive = Archive(path / "archive", vault)
    labels = {}

    def add(name, epoch, *units):
        p = Policy(epoch, training_steps=24, benchmark_steps=16)
        obj = submit(vault, Package(name, epoch, "CC0-1.0", name, units))
        entries = archive.register(obj, p)
        labels.update({e.uid: u.name for u, e in zip(units, entries, strict=True)})
        return obj, p, entries

    _, _, (alice,) = add(
        "alice", 1, Unit("commute", "a + b = b + a", "Nat.add_comm a b", "rule")
    )
    _, _, (bob,) = add(
        "bob",
        2,
        Unit(
            "shift",
            "a + 3 = 3 + a",
            f"RF.{alice.uid} a 3",
            "specialization",
            (alice.uid,),
        ),
    )
    obj, p, _ = add(
        "carol",
        3,
        Unit("first", "2 + 8 = 10", f"RF.{alice.uid} 2 8", "2 + 8 = 10", (alice.uid,)),
        Unit("second", "7 + 3 = 10", f"RF.{bob.uid} 7", "7 + 3 = 10", (bob.uid,)),
    )
    controls = [
        Unit("controlA", "2 + 3 = 5", "rfl", "2 + 3 = 5"),
        Unit("controlB", "4 + 6 = 10", "rfl", "4 + 6 = 10"),
    ]
    hidden = generate(b"local" * 8, 3, 16)[1]
    registry = Key.generate()
    snapshot = Beneficiaries(p.epoch, tuple((s, s) for s in ("alice", "bob", "carol")))
    report = assess(
        archive,
        obj,
        p,
        controls,
        hidden,
        snapshot=snapshot,
        signature=registry.sign(snapshot.message()),
        authority=registry.public_key(),
    )
    issuer, worker = Key.generate(), Key.generate()
    event = ProfitEvent(
        "synthetic-order", "USD", 12000, 2000, report.basis, p.royalty_bps
    )
    receipt = report.authorize(event, worker)
    split = receipt[0]
    ledger = ProfitBook(path / "book", issuer.public_key(), worker.public_key())
    ledger.post(event, issuer.sign(event.message()), receipt)

    def metric(x):
        return float(x) / 1_000_000

    lineage = lineage_impact(report.impact, report.graph)
    return dict(
        lineage_table_lookups=lineage.evaluations,
        fixed_proof_availability={
            labels[u.uid]: dict(
                shapley=metric(u.shapley),
                exact_micro_mse=str(u.shapley),
                standard_error=metric(u.standard_error),
                leave_one_out=metric(u.leave_one_out),
            )
            for u in lineage.units
        },
        example_only=True,
        metric="reduction of mean squared error",
        currency="USD cents",
        evaluations=report.impact.evaluations,
        delta=metric(report.impact.delta),
        unit_impact={
            labels[i.uid]: dict(
                shapley=metric(i.shapley),
                exact_micro_mse=str(i.shapley),
                standard_error=metric(i.standard_error),
                alone=metric(i.alone),
                leave_one_out=metric(i.leave_one_out),
                per_seed=[metric(v) for v in i.repeats],
            )
            for i in report.impact.units
        },
        interactions={
            labels[a] + " + " + labels[b]: metric(x)
            for (a, b), x in report.impact.interactions.items()
        },
        verified_graph={
            labels[u]: [labels[parent] for parent in parents]
            for u, parents in report.graph.items()
        },
        gross=event.gross,
        cost=event.cost,
        profit=ledger.reconcile(event.order),
        credits={
            owner: ledger.balance(owner, event.currency)
            for owner in ("alice", "bob", "carol")
        },
        credits_detail=[
            dict(
                source=labels[r.source],
                citation=labels[r.citation],
                distance=r.distance,
                recipient=r.recipient,
                amount=r.amount,
            )
            for r in split.lines
        ],
    )


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))
