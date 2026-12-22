import pytest

from protocol.subnet import commitment, weights
from storage import Vault
from royalties.rewards import Rewards


def test_sdk_dry_run():
    m = Vault({}).put("1", b"example")
    msg = commitment(17, 9, m)
    assert msg.netuid == 17 and msg.max_burn_tao.rao == 0 and "example" not in msg.data
    out = weights(
        17, Rewards({"u": 2, "v": 3, "w": 5}, {}, 100, 9), {"u": 4, "v": 4, "w": 7}
    )
    assert out.uids == [4, 7] and out.weights == [0.5, 0.5]
    with pytest.raises(ValueError):
        weights(17, Rewards({}, {}, 0, 9), {})
