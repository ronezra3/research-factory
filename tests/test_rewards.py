from dataclasses import replace
import pytest
from cryptography.exceptions import InvalidSignature
from tests.test_protocol import key, p
from royalties.rewards import Evidence, attest, evaluate, Ledger


def test_gate_confidence_bonus_and_settlement(tmp_path):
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
    assert rewards.weights == {"a": 8400, "b": 8000}
    assert rewards.payouts == {"a": 735, "old": 315, "b": 1000}
    path = tmp_path / "ledger"
    Ledger(path).post(p.epoch, rewards)
    assert Ledger(path).balance("old") == 315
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
