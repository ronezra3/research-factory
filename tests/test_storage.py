from dataclasses import replace

import pytest

from storage import Vault


def test_authenticated_objects():
    objects = {}
    vault = Vault(objects)
    m = vault.put("epoch1", "private proof".encode())
    n = vault.put("epoch2", b"private proof")
    assert m.commitment != n.commitment
    assert b"private proof" not in objects["epoch1"]
    assert vault.read(m) == b"private proof"
    with pytest.raises(ValueError):
        vault.put("epoch1", b"replacement")
    with pytest.raises(ValueError):
        vault.read(replace(m, uid="epoch2"))
    vault.rotate()
    assert vault.read(m) == b"private proof"
    objects["epoch1"] = objects["epoch2"]
    with pytest.raises(ValueError):
        vault.read(m)
    vault.revoke("epoch2")
    with pytest.raises(KeyError):
        vault.read(n)


def test_restart_with_external_key(tmp_path):
    from storage.disk import DiskVault
    from secrets import token_bytes
    from cryptography.exceptions import InvalidTag

    path = tmp_path / "sealed"
    key = token_bytes(32)
    m = DiskVault(path, key).put("1", b"private data")
    assert DiskVault(path, key).read(m) == b"private data"
    with pytest.raises(InvalidTag):
        DiskVault(path, token_bytes(32)).read(m)
    assert b"private data" not in path.read_bytes()
    new = token_bytes(32)
    DiskVault(path, key).rotate(new)
    assert DiskVault(path, new).read(m) == b"private data"
    DiskVault(path, new).revoke("1")
    with pytest.raises(KeyError):
        DiskVault(path, new).read(m)
