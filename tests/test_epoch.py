from dataclasses import replace
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from cryptography.exceptions import InvalidSignature
from miner import submit
from protocol import encode
from protocol.inbox import Inbox, sign
from storage import Vault
from tests.test_protocol import p, pkg, key


def prepare(path):
    keys = {name: Key.generate() for name in ("alice", "bob", "cara")}
    vault = Vault({})

    def connect():
        return Inbox(
            path,
            p,
            p.sign(key),
            key.public_key(),
            {name: k.public_key() for name, k in keys.items()},
        )

    q = connect()
    envelopes = []
    for i, name in enumerate(keys):
        unit = replace(pkg.units[0], name=f"example{i}")
        obj = submit(vault, replace(pkg, miner=name, units=(unit,)))
        envelopes.append(sign(p, obj, name, keys[name]))
    for s in envelopes[:2]:
        q.admit(s, vault)
    return connect, envelopes, vault


def test_close_blocks_late_admission_and_binds_every_object(tmp_path):
    connect, items, vault = prepare(tmp_path / "q")
    q = connect()
    wrong = Key.generate()
    with pytest.raises(ValueError):
        q.close(wrong)
    cutoff, sig = q.close(key)
    assert len(cutoff.members) == 2
    assert b"private" not in encode(cutoff) and b"example0" not in encode(cutoff)
    key.public_key().verify(sig, cutoff.message())
    with pytest.raises(InvalidSignature):
        key.public_key().verify(
            sig, replace(cutoff, members=cutoff.members[:1]).message()
        )
    with pytest.raises(ValueError, match="closed"):
        connect().admit(items[2], vault)
    assert connect().close(key) == (cutoff, sig)
    assert q.take() == items[0].manifest


def test_replay_requires_exact_coverage_and_independent_agreement(tmp_path):
    from protocol.epoch import Verdict, fingerprint
    from validator.epoch import replay, endorse, quorum
    from fractions import Fraction

    connect, items, _ = prepare(tmp_path / "q")
    boundary = connect().close(key)
    worker = Key.generate()
    validators = [Key.generate() for _ in range(3)]
    keys = [k.public_key() for k in validators]

    def signed(i, score, graph=True):
        v = Verdict(
            fingerprint(boundary[0]),
            fingerprint(items[i].manifest),
            True,
            True,
            score,
            1,
            graph,
        )
        return v, worker.sign(v.message())

    records = [signed(0, 5), signed(1, 11)]

    def run(rows):
        return replay(
            p,
            boundary,
            key.public_key(),
            worker.public_key(),
            rows,
            {"alice": 4, "bob": 8},
        )

    expected = run(records)
    assert expected == run(records[::-1])
    assert expected.allocations == ((4, 3), (8, 9))
    assert expected.shares() == {4: Fraction(1, 4), 8: Fraction(3, 4)}
    assert run([signed(0, 5, False), records[1]]).allocations == expected.allocations
    for bad in (records[:1], [records[0]] * 2, records + [signed(2, 5)]):
        with pytest.raises(ValueError):
            run(bad)
    with pytest.raises(InvalidSignature):
        run([(replace(records[0][0], score=999), records[0][1]), records[1]])
    votes = [endorse(expected, k) for k in validators]
    legacy = (votes[0][0], validators[0].sign(b"rf.decision.v1" + encode(expected)))
    with pytest.raises(InvalidSignature):
        quorum(expected, [legacy, votes[1]], keys, 2)
    assert quorum(expected, votes[:2], keys, 2)
    with pytest.raises(ValueError):
        quorum(expected, [votes[0], votes[0]], keys, 2)
    with pytest.raises(InvalidSignature):
        quorum(run([signed(0, 6), records[1]]), votes, keys, 2)


def test_freeze_requires_all_and_only_accepted_manifests(tmp_path):
    from protocol.epoch import Verdict, fingerprint
    from validator.epoch import replay, endorse
    from release.journal import Journal

    connect, items, _ = prepare(tmp_path / "q")
    boundary = connect().close(key)
    worker = Key.generate()
    validators = [Key.generate(), Key.generate()]
    keys = [k.public_key() for k in validators]
    rows = []
    for i, item in enumerate(items[:2]):
        v = Verdict(
            fingerprint(boundary[0]),
            fingerprint(item.manifest),
            i == 0,
            i == 0,
            0,
            0,
            False,
        )
        rows.append((v, worker.sign(v.message())))
    decision = replay(
        p, boundary, key.public_key(), worker.public_key(), rows, {"alice": 4, "bob": 8}
    )
    assert not decision.shares()
    votes = [endorse(decision, k) for k in validators]
    release = Journal(
        tmp_path / "journal",
        Key.generate(),
        [Key.generate().public_key() for _ in range(2)],
        2,
    )

    def freeze(selection):
        return release.freeze_decision(decision, votes, keys, 2, selection)

    for invalid in (
        [],
        [items[1].manifest],
        [items[0].manifest] * 2,
        [s.manifest for s in items],
    ):
        with pytest.raises(ValueError):
            freeze(invalid)
    assert freeze([items[0].manifest]).objects == (items[0].manifest,)
    with pytest.raises(ValueError):
        freeze([items[0].manifest])
