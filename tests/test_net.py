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
