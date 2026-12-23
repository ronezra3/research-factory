from dataclasses import replace
from hashlib import sha256
import pytest
from cryptography.exceptions import InvalidSignature
from tests.test_protocol import key, p
from royalties.rewards import Evidence, attest, evaluate, Ledger
from protocol import encode


def test_gate_confidence_utility_and_settlement(tmp_path):
    record = Evidence("a", 100, 10, True, True, True)
    entries = [
        record,
        replace(record, uid="b", graph=False),
        replace(record, uid="c", verified=False),
        replace(record, uid="d", novel=False),
        replace(record, uid="e", error=51),
    ]
    signatures = [attest(p, r, key) for r in entries]
    parents = {r.uid: () for r in entries} | {"old": ()}
    parents["a"] = ("old",)
    authors = {i: i for i in parents}
    rewards = evaluate(p, entries, signatures, key.public_key(), 2050, parents, authors)
    assert rewards.weights == {"a": 80, "b": 80}
    assert rewards.payouts == {"a": 718, "old": 307, "b": 1025}
    # Graph-match metadata cannot change the score or the verified royalty graph.
    flipped = [replace(r, graph=not r.graph) for r in entries]
    assert evaluate(
        p, flipped, [attest(p, r, key) for r in flipped],
        key.public_key(), 2050, parents, authors
    ) == rewards
    legacy = key.sign(b"rf.evidence.v1" + sha256(p.message()).digest() + encode(record))
    with pytest.raises(InvalidSignature):
        evaluate(p, entries, [legacy, *signatures[1:]], key.public_key(), 2050, parents, authors)
    path = tmp_path / "ledger"
    Ledger(path).post(p.epoch, rewards)
    assert Ledger(path).balance("old") == 307
    with pytest.raises(ValueError):
        Ledger(path).post(p.epoch, rewards)
    with pytest.raises(InvalidSignature):
        evaluate(
            replace(p, epoch=43),
            entries,
            signatures,
            key.public_key(),
            2050,
            parents,
            authors,
        )
