from dataclasses import replace
import pytest
from cryptography.exceptions import InvalidSignature
from tests.test_protocol import key, p


def test_signed_net_rewards_debit_regressions_and_cap_overlap():
    from royalties.net import PackageRun, Removal, evaluate_net, message

    parents = {"x": ("prior",), "y": (), "z": (), "prior": ()}
    owners = {"x": "lab", "y": "lab", "z": "lab", "prior": "retired"}
    rows = tuple(
        Removal(uid, bits * 6, True, True, True)
        for uid, bits in zip("xyz", ("0000", "0000", "1111"))
    )
    a = PackageRun("1000" * 6, "1100" * 6, rows)

    def evaluate(run):
        sig = key.sign(message(p, [run], parents, owners, 1000))
        return evaluate_net(p, [run], sig, key.public_key(), 1000, parents, owners)

    result = evaluate(a)
    assert result.rewards.payouts == {"lab": 850, "retired": 150}
    assert result.units["z"].lost == 12 and result.units["z"].net == -12
    assert sum(result.rewards.weights.values()) == 6 * 1_000_000
    # Audit metadata must not bias even capped weights or historical royalties.
    mismatch = replace(a, removed=(replace(rows[0], graph=False), *rows[1:]))
    assert evaluate(mismatch).rewards == result.rewards
    assert evaluate(replace(a, baseline="0011" * 6)).rewards.payouts == {}
    assert (
        evaluate(
            replace(a, removed=tuple(replace(r, novel=False) for r in rows))
        ).rewards.payouts
        == {}
    )
    with pytest.raises(InvalidSignature):
        evaluate_net(
            p,
            [a],
            key.sign(message(p, [a], parents, owners, 1000)),
            key.public_key(),
            1001,
            parents,
            owners,
        )


def test_sparse_or_negative_effect_and_mismatched_benchmark_never_pay():
    from royalties.net import effect, PackageRun, Removal, evaluate_net, message

    assert effect("1000" + "0000" * 5, "0000" * 6).lower_micro == 0
    assert effect("0000" * 6, "1111" * 6).lower_micro == 0
    with pytest.raises(ValueError):
        effect("01", "01")
    parents = {"u": (), "v": ()}
    owners = {"u": "one", "v": "two"}
    a = PackageRun(
        "0000" * 6, "1000" * 6, (Removal("u", "0000" * 6, True, True, True),)
    )
    b = PackageRun(
        "0010" * 6, "1110" * 6, (Removal("v", "0010" * 6, True, True, True),)
    )
    sig = key.sign(message(p, [a, b], parents, owners, 100))
    with pytest.raises(ValueError, match="unmatched"):
        evaluate_net(p, [a, b], sig, key.public_key(), 100, parents, owners)


def test_large_contest_requires_holm_significance_and_separate_signature():
    from royalties.net import (
        PackageRun,
        Removal,
        evaluate_tactics,
        tactic_message,
        message,
    )

    policy = replace(p, benchmark_steps=192)
    owners = {f"u{i}": str(i // 4) for i in range(8)}
    parents = {u: () for u in owners}
    zero = "0000" * 48
    full = "1000" * 48

    def package(start):
        return PackageRun(
            zero,
            full,
            tuple(
                Removal(
                    f"u{i}",
                    zero if i == 0 else "0000" * 7 + "1000" * 41,
                    True,
                    True,
                    True,
                )
                for i in range(start, start + 4)
            ),
        )

    runs = [package(0), package(4)]

    def evaluate(s):
        return evaluate_tactics(policy, runs, s, key.public_key(), 100, parents, owners)

    with pytest.raises(InvalidSignature):
        evaluate(key.sign(message(policy, runs, parents, owners, 100)))
    out = evaluate(key.sign(tactic_message(policy, runs, parents, owners, 100)))
    assert out.rewards.payouts == {"0": 100}
    flipped = [replace(r, removed=tuple(replace(u, graph=False) for u in r.removed)) for r in runs]
    sig = key.sign(tactic_message(policy, flipped, parents, owners, 100))
    assert evaluate_tactics(policy, flipped, sig, key.public_key(), 100, parents, owners).rewards == out.rewards
    assert out.units["u1"].lower_micro > 0 and "u1" not in out.rewards.weights
