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
