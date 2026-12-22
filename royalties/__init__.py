"""Integer accounting only. Caller supplies verified eligible utility weights."""

from royalties.citations import distribute


def allocate(budget, weights, parents, authors, bps=3000):
    if any(type(w) is not int for w in weights.values()):
        raise ValueError("expected integer weights")
    return distribute(budget, weights, parents, authors, bps).balances()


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
