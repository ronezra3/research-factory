"""Experimental two-unit evaluation class. No scientific novelty inferred."""

from dataclasses import dataclass
from hashlib import sha256
from statistics import stdev
import hmac
import json
import math

from protocol import encode, decode, validate, Unit
from training.language import VOCAB, build, run_trial
from verifier import verify

CLASS = "rf.proof-lm.signed.v1"
REPEATS = 4


@dataclass(frozen=True)
class LanguageReceipt:
    policy: str
    manifest: str
    split_commitment: str
    checkpoint: str
    tokenizer: str
    library_matches: int
    adaptation_tokens: int
    control: int
    candidate: int
    gain: int
    marginals: tuple[int, int]
    error_milli: int
    reward_eligible: bool = False

    def message(self):
        return CLASS.encode() + encode(self)


def evaluate_language(queue, vault, signer, secret):
    p = queue.policy
    if len(secret) < 32 or p.benchmark_steps != 120 or not 1 <= p.training_steps <= 500:
        raise ValueError("unsupported evaluation policy")
    lease = queue.claim()
    try:
        result = _evaluate(p, lease.manifest, vault, secret)
        signature = signer.sign(result.message())
    except ValueError:
        queue.complete(lease, failed=True)
        raise
    queue.complete(lease)
    return result, signature


def _evaluate(p, obj, vault, secret):
    package = decode(vault.read(obj))
    units = validate(package, p)
    by_statement = {u.statement: u for u in units}
    operators = {op: by_statement.get(f"a {op} b = b {op} a") for op in "+*"}
    if len(units) != 2 or any(
        u is None or u.training != "variable-first" for u in operators.values()
    ):
        raise ValueError("expected one commutativity template per operator")
    if any(u.name.startswith("sample") for u in units):
        raise ValueError("reserved name")
    seed = hmac.digest(secret, CLASS.encode() + p.message(), "sha256")
    data = build(int.from_bytes(seed, "big"))
    # Verify reference targets and actual submitted theorem applications.
    samples = []
    for split, rows in data.items():
        for row in rows:
            name = f"sample{len(samples)}"
            samples.append(Unit(name, row.statement, row.proof, "reference"))
            if split == "train" and not row.reverse:
                dep = operators[row.op].name
                proof = f"RF.{dep} {' '.join(row.args)}"
                samples.append(
                    Unit(name + "app", row.statement, proof, "instance", (dep,))
                )
    proofs = verify(list(units) + samples, p.seconds)
    if not all(r.graph_matches for r in proofs.values()):
        raise ValueError("unexpected formal dependencies")
    trials = [
        run_trial(data, i, steps=p.training_steps, architecture="transformer")
        for i in range(REPEATS)
    ]
    if len({t["reference"] for t in trials}) != 1:
        raise ValueError("reference drift")
    control = sum(t["arms"]["control"]["correct"] for t in trials)
    candidate = sum(t["arms"]["both"]["correct"] for t in trials)
    diff = [
        t["arms"]["both"]["correct"] - t["arms"]["control"]["correct"] for t in trials
    ]
    # Use half-example units to represent two-player Shapley totals exactly.
    return LanguageReceipt(
        sha256(p.message()).hexdigest(),
        sha256(encode(obj)).hexdigest(),
        sha256(seed).hexdigest(),
        trials[0]["reference"],
        sha256(json.dumps(VOCAB).encode()).hexdigest(),
        sum(
            bool(proofs[u.name].library_matches or proofs[u.name].instances)
            for u in units
        ),
        trials[0]["arms"]["both"]["tokens"],
        control * 2,
        candidate * 2,
        2 * (candidate - control),
        tuple(int(2 * sum(t["shapley"][k] for t in trials)) for k in ("add", "mul")),
        math.ceil(1000 * stdev(diff) / math.sqrt(REPEATS)),
    )


def verify_language(r, signature, worker_key, policy, manifest):
    worker_key.verify(signature, r.message())
    if (
        r.policy != sha256(policy.message()).hexdigest()
        or r.manifest != sha256(encode(manifest)).hexdigest()
        or r.tokenizer != sha256(json.dumps(VOCAB).encode()).hexdigest()
        or r.adaptation_tokens != 240 * policy.training_steps
        or r.gain != r.candidate - r.control
        or not 0 <= r.candidate <= 240 * REPEATS
        or not 0 <= r.control <= 240 * REPEATS
        or r.gain != sum(r.marginals)
        or r.reward_eligible
        or r.error_milli < 0
    ):
        raise ValueError("invalid language receipt")
    return True
