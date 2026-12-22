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


def test_independent_bundle_verification():
    from release import verify_bundle

    keys = [Ed25519PrivateKey.generate() for _ in range(3)]
    now = [10]
    signers = [k.public_key() for k in keys[1:]]
    c = Cohort("research", keys[0], signers, 2, lambda: now[0])
    v = Vault({})
    c.add(submit(v, pkg))
    c.close()
    c.freeze()
    now[0] += 90 * 86400
    msg = c.propose()
    for k in keys[1:]:
        c.approve(k.sign(msg))
    bundle = c.publish(v)
    args = (keys[0].public_key(), signers, 2, "research", now[0])
    assert verify_bundle(bundle, *args)
    for change in (
        {"packages": ()},
        {"salts": (b"0" * 32,)},
        {"approvals": {}},
        {"audit": ()},
    ):
        with pytest.raises(ValueError):
            verify_bundle(bundle | change, *args)


def test_durable_release_independent_approval_and_local_export(tmp_path):
    from release.journal import Journal, inspect_export
    from storage.disk import DiskVault
    from secrets import token_bytes

    now = [123]
    authority, a, b = [Ed25519PrivateKey.generate() for _ in range(3)]
    signers = [k.public_key() for k in (a, b)]

    def open_store():
        return Journal(tmp_path / "release", authority, signers, 2, lambda: now[0])

    v = DiskVault(tmp_path / "v", token_bytes(32))
    obj = submit(v, pkg)
    store = open_store()
    store.freeze("batch", [obj])
    with pytest.raises(ValueError):
        store.request("batch")
    now[0] += 90 * 86400
    proposal = store.request("batch")
    open_store().approve("batch", a.sign(proposal))
    path = tmp_path / "public.json"
    with pytest.raises(ValueError):
        open_store().export("batch", v, path)
    assert not path.exists()
    store.approve("batch", b.sign(proposal))
    open_store().export("batch", v, path)
    assert inspect_export(path, authority.public_key(), signers, 2, "batch", now[0])
    with pytest.raises(ValueError):
        open_store().export("batch", v, tmp_path / "second")
    with pytest.raises(ValueError):
        open_store().freeze("batch", [obj])
