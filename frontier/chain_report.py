"""Reconcile the verified public lineage experiment and hypothetical net sales."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from itertools import product
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from royalties.citations import ancestors, distribute, Beneficiaries
from royalties.profit import ProfitBook, ProfitEvent, settle
from frontier.lineage import DOMAINS, OWNERS, contexts
from frontier.chain_audit import unpack


def qualified(graph, i, edges):
    if edges is None:
        return False
    closure = ancestors("solution", dict(graph, solution=edges))
    return DOMAINS[i % 4] in closure


def account(path, graph, trials):
    issuer, worker, registry = Key.generate(), Key.generate(), Key.generate()
    result = {}
    for context, proofs in trials.items():
        model, miner = context.split(".")
        identities = sorted(set(OWNERS.values()) | {miner})
        snapshot = Beneficiaries(4, tuple((k, k) for k in identities))
        owners = snapshot.resolve(
            4,
            dict(OWNERS, solution=miner),
            registry.sign(snapshot.message()),
            registry.public_key(),
        )
        file = path / (context + ".db")

        def reopen():
            return ProfitBook(file, issuer.public_key(), worker.public_key())

        book = reopen()
        orders = []
        blocked = 0
        recipients = set()
        for i, edges in proofs:
            if not qualified(graph, i, edges):
                continue
            order = f"{model}-{miner}-{i}"
            dag = dict(graph, solution=edges)
            basis = sha256(
                json.dumps([order, dag, owners], sort_keys=True).encode()
            ).hexdigest()
            event = ProfitEvent(order, "USD", 12000, 2000, basis, 3000)
            distribution = distribute(10000, {"solution": 1}, dag, owners, 3000)
            receipt = settle(event, distribution, worker)
            args = (event, issuer.sign(event.message()), receipt)
            book.post(*args)
            try:
                book.post(*args)
            except ValueError as e:
                if (
                    "already" not in str(e)
                    and "duplicate" not in str(e)
                    and "replay" not in str(e)
                ):
                    raise
                blocked += 1
            else:
                raise RuntimeError("duplicate sale accepted")
            recipients.update(distribution.balances())
            orders.append(order)
        book = reopen()
        totals = Counter()
        for order in orders:
            totals.update(book.reconcile(order))
        balances = {a: book.balance(a, "USD") for a in sorted(recipients)}
        if sum(balances.values()) + totals["reserve"] != len(orders) * 10000:
            raise ValueError("unreconciled sales")
        result[context] = dict(
            orders=len(orders),
            replays_blocked=blocked,
            balances=balances,
            creator=totals["creator"],
            royalty=totals["royalty"],
            reserve=totals["reserve"],
        )
    return result


def compare(full, without):
    d = [a - b for a, b in zip(full, without, strict=True)]
    if len(d) != 48:
        raise ValueError("expected 12 blocks")
    blocks = [sum(d[j : j + 4]) for j in range(0, 48, 4)]
    null = [
        sum(a * b for a, b in zip(signs, blocks, strict=True))
        for signs in product((-1, 1), repeat=12)
    ]
    return dict(
        net=sum(d),
        new=d.count(1),
        lost=d.count(-1),
        p=sum(abs(x) >= abs(sum(d)) for x in null) / 4096,
    )


def summarize(records, audit):
    arms = unpack(records)
    graph = audit["graph"]
    scores = {}
    sales = {}
    units = {}
    for model in ("smol", "coder", "math"):
        masks = {}
        scores[model] = {}
        for arm in contexts():
            key = f"{model}.{arm}"
            edges = audit["dependencies"][key]
            if len(edges) != 48:
                raise ValueError("missing verdicts")
            hits = [int(qualified(graph, i, e)) for i, e in enumerate(edges)]
            masks[arm] = hits
            scores[model][arm] = dict(
                correct=sum(x is not None for x in edges),
                qualified=sum(hits),
                by_rule=[sum(hits[i::4]) for i in range(4)],
                inputs=sum(arms[model, arm]["inputs"]),
            )
            if arm in ("research", "volume"):
                sales[key] = list(enumerate(edges))
        for i in range(8):
            arm = "research" if i < 4 else "volume"
            units[f"{model}.u{i}"] = compare(masks[arm], masks[f"without{i}"])
    last = 0
    for i, row in enumerate(sorted(units.values(), key=lambda r: r["p"])):
        last = max(last, min(1, (24 - i) * row["p"]))
        row["holm"] = last
    with TemporaryDirectory() as d:
        return dict(
            scores=scores,
            units=units,
            synthetic_usd_cents=account(Path(d), graph, sales),
        )


if __name__ == "__main__":
    root = Path("results")
    data = [json.loads(s) for s in (root / "chains.jsonl").read_text().splitlines()]
    print(
        json.dumps(
            summarize(data, json.loads((root / "chain-audit.json").read_text())),
            indent=2,
        )
    )
