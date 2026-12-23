"""Exact allocation across funded competitions. Never silently reallocate failed budgets."""

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256

from .contracts import digest, require


@dataclass(frozen=True)
class Aggregation:
    budget_sha256: str
    shares: tuple[tuple[int, Fraction], ...]
    reserved: Fraction
    unavailable: tuple[str, ...]
    evidence: tuple[tuple[str, str], ...]

    def chain_weights(self):
        """Offline candidate only. A quorum and chain identity recheck are still required."""
        require(self.reserved == 0 and bool(self.shares),
                "unallocated budget: abstain rather than inflate other competitions")
        return self.shares


def aggregate(registry, epoch, records, *, replays):
    """Verify signed results and independent adapter-specific evidence checks.

    records maps competition -> (Result, signature, public_evidence).
    replays maps pinned release digest -> explicitly configured trusted adapter replay
    callable(context, result, public_evidence). No dynamic code loading.
    Missing/zero/failed-replay contests retain their budget; others still compute
    their own exact shares. Signature or context errors fail closed.
    """
    plan = registry.budget(epoch)
    enabled = {c for c, _, _ in plan.allocations}
    require(set(records) <= enabled, "unexpected competition")
    shares = {}
    unavailable = []
    evidence = []
    reserve = Fraction()
    for competition, context_digest, bps in plan.allocations:
        fraction = Fraction(bps, 10000)
        ctx, _ = registry.context(competition, epoch)
        require(digest(ctx) == context_digest, "competition context changed")
        if competition not in records or ctx.release_sha256 not in replays:
            reserve += fraction
            unavailable.append(competition)
            continue
        result, signature, public_evidence = records[competition]
        registry.verify_result(competition, epoch, result, signature)
        require(isinstance(public_evidence, bytes)
                and sha256(public_evidence).hexdigest() == result.evidence_sha256,
                "evidence digest mismatch")
        try:
            replayed = replays[ctx.release_sha256](ctx, result, public_evidence) is True
        except Exception:
            # A broken replay cannot earn a share or trigger reallocation.
            replayed = False
        if not replayed:
            reserve += fraction
            unavailable.append(competition)
            continue
        total = sum(w for _, w in result.weights)
        if not total:
            reserve += fraction
            unavailable.append(competition)
            continue
        evidence.append((competition, digest(result)))
        for uid, weight in result.weights:
            if weight:
                shares[uid] = shares.get(uid, Fraction()) + fraction * Fraction(weight, total)
    require(sum(shares.values(), reserve) == 1, "allocation conservation")
    return Aggregation(digest(plan), tuple(sorted(shares.items())), reserve,
                       tuple(unavailable), tuple(evidence))
