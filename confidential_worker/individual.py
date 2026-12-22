"""Local, non-paying, private four-example screen. Only the receipt leaves the worker."""

from dataclasses import dataclass, replace
from hashlib import sha256
import hmac
import json
import re
from attribution.impact import measure
from protocol import decode, encode, validate
from training.individual import corpus, make_block, paired_fits
from training.language import validate as check_overlap
from verifier import verify
from protocol import Unit

DOMAIN = b"rf.private.individual.v1"


@dataclass(frozen=True)
class Screen:
    policy: str
    manifest: str
    commitment: str
    fits: int
    gain: int
    reward_eligible: bool = False

    def message(self):
        return DOMAIN + encode(self)


def check(receipt, signature, key, policy, obj):
    key.verify(signature, receipt.message())
    if (
        receipt.policy != sha256(policy.message()).hexdigest()
        or receipt.manifest != sha256(encode(obj)).hexdigest()
        or not re.fullmatch("[a-f0-9]{64}", receipt.commitment)
        or receipt.fits != 32
        or type(receipt.gain) is not int
        or abs(receipt.gain) > 256
        or receipt.reward_eligible is not False
    ):
        raise ValueError("invalid screen")
    return True


def schedule(units, seed):
    if len(units) != 4:
        raise ValueError("four units required")
    chosen = []
    for u, row in zip(units, corpus(0)["candidates"], strict=True):
        match = re.search(r"\b[1-9][0-9]{3}\b", u.statement)
        if not match:
            raise ValueError("expected four-digit literal")
        n = int(match[0])
        expected = replace(row, number=n)
        if (
            n in chosen
            or u.statement != expected.statement
            or u.proof != expected.proof
            or u.training != u.statement + " := " + u.proof
            or u.dependencies
        ):
            raise ValueError("unsupported example")
        chosen.append(n)
    pool = sorted(
        range(1000, 10000),
        key=lambda x: hmac.digest(seed, str(x).encode(), "sha256"),
    )
    if set(chosen).intersection(pool[:140]):
        raise ValueError("overlap with fixed evaluation schedule")
    return [x for pair in zip(chosen, pool[:4], strict=True) for x in pair] + pool[4:]


def evaluate(queue, vault, signer, secret):
    p = queue.policy
    if len(secret) < 32 or p.benchmark_steps != 128 or not 1 <= p.training_steps <= 32:
        raise ValueError("unsupported screen")
    lease = queue.claim()
    try:
        units = validate(decode(vault.read(lease.manifest)), p)
        seed = hmac.digest(secret, DOMAIN + p.message(), "sha256")
        numbers = schedule(units, seed)
        trials = []
        for block in range(2):
            data = make_block(numbers, block)
            check_overlap(data)
            rows = [r for k, group in data.items() if k != "candidates" for r in group]
            references = [
                Unit(f"ref{i}", r.statement, r.proof, "reference")
                for i, r in enumerate(rows)
            ]
            verify(list(units) + references, p.seconds)
            trials.append(
                paired_fits(data, block, "transformer", 200, p.training_steps)
            )
        ids = tuple(u.uid for u in units)

        def utility(block, s):
            mask = sum(1 << i for i, uid in enumerate(ids) if uid in s)
            return trials[block]["arms"][mask]["correct"]

        impact = measure(ids, utility, 2)
        private = {u.uid: 2 * u.shapley for u in impact.units}
        record = json.dumps(
            [trials, {k: str(v) for k, v in private.items()}], sort_keys=True
        ).encode()
        receipt = Screen(
            sha256(p.message()).hexdigest(),
            sha256(encode(lease.manifest)).hexdigest(),
            hmac.digest(seed, record, "sha256").hex(),
            impact.evaluations,
            int(2 * impact.delta),
        )
        signature = signer.sign(receipt.message())
    except ValueError:
        queue.complete(lease, failed=True)
        raise
    queue.complete(lease)
    return receipt, signature, private
