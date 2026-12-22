"""Integer accounting only. Caller supplies verified eligible utility weights."""

from collections import Counter
from graphlib import TopologicalSorter


def allocate(budget, weights, parents, authors, bps=3000):
    if (
        type(budget) is not int
        or budget < 0
        or type(bps) is not int
        or not 0 <= bps <= 10000
        or not parents.keys() == authors.keys()
        or not weights.keys() <= parents.keys()
        or any(type(w) is not int for w in weights.values())
    ):
        raise ValueError("invalid ledger")
    ancestors = {}
    for uid in TopologicalSorter(parents).static_order():
        if uid not in parents:
            raise ValueError("unknown ancestor")
        ancestors[uid] = set(parents[uid])
        for dep in parents[uid]:
            ancestors[uid].update(ancestors[dep])
    ledger = Counter()
    total = sum(max(w, 0) for w in weights.values())
    for uid, w in sorted(weights.items()):
        if w <= 0:
            continue
        amount = budget * w // total
        creator = authors[uid]
        recipients = sorted({authors[d] for d in ancestors[uid]} - {creator})
        pool = amount * bps // 10000 if recipients else 0
        ledger[creator] += amount - pool
        for recipient in recipients:
            ledger[recipient] += pool // len(recipients)
    return dict(+ledger)


def allocate_linked(budget, weights, parents, authors, beneficiaries, bps=3000):
    """Use a trusted, epoch-frozen alias map. This cannot discover unknown links."""
    if not set(authors.values()) <= beneficiaries.keys():
        raise ValueError("missing beneficiary")
    if any(
        not isinstance(v, str) or not v.strip() or beneficiaries.get(v, v) != v
        for v in beneficiaries.values()
    ):
        raise ValueError("expected a flat beneficiary snapshot")
    return allocate(
        budget, weights, parents, {i: beneficiaries[a] for i, a in authors.items()}, bps
    )
