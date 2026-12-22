import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from release import Cohort
from storage import Vault
from miner import submit
from tests.test_protocol import pkg
from dataclasses import replace


def test_embargo_approval_replay_and_all_or_nothing():
    keys = [Ed25519PrivateKey.generate() for _ in range(3)]
    clock = [100]
    c = Cohort(
        "epoch1", keys[0], [k.public_key() for k in keys[1:]], 2, lambda: clock[0]
    )
    objects = {}
    v = Vault(objects)
    m = submit(v, pkg)
    n = submit(v, replace(pkg, miner="bob"))
    c.add(m)
    c.add(n)
    c.close()
    c.freeze()
    with pytest.raises(ValueError):
        c.propose()
    clock[0] += 90 * 86400
    proposal = c.propose()
    c.approve(keys[1].sign(proposal))
    with pytest.raises(ValueError):
        c.approve(keys[1].sign(proposal))
    with pytest.raises(ValueError):
        c.publish(v)
    c.approve(keys[2].sign(proposal))
    saved = objects[n.uid]
    objects[n.uid] = b"broken"
    with pytest.raises(ValueError):
        c.publish(v)
    assert c.state == "MANUAL_APPROVAL"
    objects[n.uid] = saved
    bundle = c.publish(v)
    assert len(bundle["packages"]) == 2 and c.state == "PUBLISHED"
    with pytest.raises(ValueError):
        c.publish(v)
