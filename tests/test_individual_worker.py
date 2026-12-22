from dataclasses import replace
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from miner import submit
from protocol import Package, Policy, Unit
from protocol.inbox import Inbox, sign
from storage import Vault
from training.individual import corpus


def test_miner_to_validator_keeps_private_attribution_and_rejects_tampering(tmp_path):
    from confidential_worker.individual import evaluate, check

    authority, miner, worker = [Key.generate() for _ in range(3)]
    policy = Policy(23, training_steps=1, benchmark_steps=128, seconds=120)
    q = Inbox(
        tmp_path / "inbox",
        policy,
        policy.sign(authority),
        authority.public_key(),
        {"lab": miner.public_key()},
    )
    vault = Vault({})
    units = tuple(
        Unit(f"unit{i}", r.statement, r.proof, r.statement + " := " + r.proof)
        for i, r in enumerate(corpus(0)["candidates"])
    )
    obj = submit(vault, Package("lab", 23, "CC0", "Example", units))
    q.admit(sign(policy, obj, "lab", miner), vault)
    receipt, signature, private = evaluate(q, vault, worker, b"a" * 32)
    assert check(receipt, signature, worker.public_key(), policy, obj)
    assert set(private) == {u.uid for u in units}
    assert sum(private.values()) == receipt.gain
    assert receipt.fits == 32 and receipt.reward_eligible is False
    assert all(u.uid not in str(receipt) for u in units)
    with pytest.raises(InvalidSignature):
        check(
            replace(receipt, gain=1 + receipt.gain),
            signature,
            worker.public_key(),
            policy,
            obj,
        )


def test_miner_cannot_move_a_hidden_example_out_of_the_evaluation_set():
    from confidential_worker.individual import schedule

    rows = corpus(0)["candidates"]
    rows[0] = replace(rows[0], number=6823)
    units = tuple(
        Unit(f"unit{i}", r.statement, r.proof, r.statement + " := " + r.proof)
        for i, r in enumerate(rows)
    )
    with pytest.raises(ValueError, match="overlap"):
        schedule(units, b"z" * 32)
