from dataclasses import replace
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from miner import submit
from protocol import Package, Policy, Unit
from protocol.inbox import Inbox, sign
from storage import Vault
from confidential_worker.language import evaluate_language, verify_language


def test_signed_language_model_flow(tmp_path):
    authority, miner, worker = [Key.generate() for _ in range(3)]
    p = Policy(23, training_steps=5, benchmark_steps=120)
    q = Inbox(
        tmp_path / "inbox",
        p,
        p.sign(authority),
        authority.public_key(),
        {"lab": miner.public_key()},
    )
    vault = Vault({})
    units = (
        Unit("add", "a + b = b + a", "Nat.add_comm a b", "variable-first"),
        Unit("mul", "a * b = b * a", "Nat.mul_comm a b", "variable-first"),
    )
    obj = submit(vault, Package("lab", 23, "CC0", "Example", units))
    q.admit(sign(p, obj, "lab", miner), vault)
    result, sig = evaluate_language(q, vault, worker, b"s" * 32)
    assert verify_language(result, sig, worker.public_key(), p, obj)
    assert result.library_matches == 2 and not result.reward_eligible
    assert result.adaptation_tokens == 1200
    assert sum(result.marginals) == result.gain
    assert "Nat.add_comm" not in str(result)
    with pytest.raises(InvalidSignature):
        verify_language(replace(result, gain=200), sig, worker.public_key(), p, obj)
