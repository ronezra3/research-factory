"""Run two public example labs without wallets, services or live data."""

from pathlib import Path
from tempfile import TemporaryDirectory
from secrets import token_bytes
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from protocol import Policy, Package, Unit
from protocol.inbox import Inbox, sign
from protocol.subnet import commitment
from storage.disk import DiskVault
from confidential_worker.pilot import run
from miner import submit
from verifier import Registry
from validator import check
from validator.epoch import replay as recompute, quorum, endorse
from protocol.epoch import Verdict, fingerprint
from royalties.rewards import evaluate, Ledger


def simulate():
    with TemporaryDirectory(prefix="rf-local-") as tmp:
        return _epoch(Path(tmp))


def _epoch(path):
    authority = Ed25519PrivateKey.generate()
    worker = Ed25519PrivateKey.generate()
    miners = {name: Ed25519PrivateKey.generate() for name in ("alpha", "beta")}
    roster = {name: k.public_key() for name, k in miners.items()}
    p = Policy(1, training_steps=24, benchmark_steps=3)
    signature = p.sign(authority)
    wrapping = token_bytes(32)
    secret = token_bytes(32)
    vault = DiskVault(path / "sealed", wrapping)

    def connect():
        return Inbox(path / "inbox", p, signature, authority.public_key(), roster)

    inbox = connect()
    manifests = {}
    intents = []
    registry = Registry()
    for name, statement in zip(miners, ("2 + 8 = 10", "7 + 3 = 10"), strict=True):
        unit = Unit(name, statement, "rfl", statement)
        package = Package(name, p.epoch, "CC0-1.0", name, (unit,))
        obj = submit(vault, package)
        manifests[name] = obj
        intents.append(commitment(1, p.epoch, obj))
        envelope = sign(p, obj, name, miners[name])
        inbox.admit(envelope, vault)
    replay = False
    try:
        connect().admit(envelope, vault)
    except ValueError as e:
        if str(e) != "quota":
            raise
        replay = True
    boundary = inbox.close(authority)
    validators = [Ed25519PrivateKey.generate() for _ in range(3)]
    registration = {name: i for i, name in enumerate(sorted(roster))}
    records = []
    entries = []
    signatures = []
    authors = {}
    verified = receipts = fits = 0
    control = Unit("base", "2 + 3 = 5", "rfl", "2 + 3 = 5")
    for name, obj in manifests.items():
        result = run(
            connect(),
            DiskVault(path / "sealed", wrapping),
            worker,
            [control],
            secret,
            registry,
        )
        check(result.receipt, result.signature, worker.public_key(), p, obj)
        receipts += 1
        verified += result.receipt.verified
        fits += result.fits
        (evidence,) = result.entries
        verdict = Verdict(
            fingerprint(boundary[0]),
            fingerprint(obj),
            evidence.verified,
            evidence.novel,
            evidence.marginal,
            evidence.error,
            evidence.graph,
        )
        records.append((verdict, worker.sign(verdict.message())))
        entries.extend(result.entries)
        signatures.extend(result.signatures)
        authors.update({e.uid: name for e in result.entries})
    rewards = evaluate(
        p,
        entries,
        signatures,
        worker.public_key(),
        10000,
        {uid: () for uid in authors},
        authors,
    )
    votes = []
    for i, validator in enumerate(validators):
        decision = recompute(
            p,
            boundary,
            authority.public_key(),
            worker.public_key(),
            records[i:] + records[:i],
            registration,
        )
        votes.append(endorse(decision, validator))
    quorum(decision, votes, [k.public_key() for k in validators], 2)
    expected = {registration[authors[u]]: w for u, w in rewards.weights.items()}
    if dict((uid, w) for uid, w in decision.allocations if w) != expected:
        raise ValueError("validator and private ledger disagree")
    ledger = Ledger(path / "ledger")
    ledger.post(p.epoch, rewards)
    return dict(
        labs=len(miners),
        validator_votes=len(votes),
        admitted=len(boundary[0].members),
        accepted_objects=len(decision.accepted),
        commitment_intents=len(intents),
        verified_receipts=receipts,
        verified_units=verified,
        model_fits=fits,
        duplicate_blocked=replay,
        novelty="unreviewed",
        credits=sum(ledger.balance(a) for a in miners),
        weights_submitted=0,
        network="offline",
    )


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
