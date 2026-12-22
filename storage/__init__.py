"""Single-process envelope encryption. Keep this vault out of validators."""

from dataclasses import dataclass
from hashlib import sha256
from secrets import token_bytes

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@dataclass(frozen=True)
class Manifest:
    uid: str
    commitment: str
    digest: str


def seal(key, data, uid):
    nonce = token_bytes(12)
    return nonce + key.encrypt(nonce, data, b"rf.v1|" + uid.encode())


def unseal(key, blob, uid):
    return key.decrypt(blob[:12], blob[12:], b"rf.v1|" + uid.encode())


class Vault:
    def __init__(self, objects):
        self.objects = objects
        self._master = AESGCM(token_bytes(32))
        self._keys = {}
        self._inventory = {}

    def put(self, uid, data):
        if not uid or uid in self._inventory:
            raise ValueError("immutable object")
        key, salt = token_bytes(32), token_bytes(32)
        blob = seal(AESGCM(key), salt + data, uid)
        manifest = Manifest(
            uid, sha256(salt + data).hexdigest(), sha256(blob).hexdigest()
        )
        if hasattr(self.objects, "put_once"):
            self.objects.put_once(uid, blob)
        elif uid in self.objects:
            raise ValueError("immutable object")
        else:
            self.objects[uid] = blob
        self._keys[uid] = seal(self._master, key, uid)
        self._inventory[uid] = manifest
        return manifest

    def read(self, manifest):
        return self.open_for_release(manifest)[1]

    def open_for_release(self, manifest):
        uid = manifest.uid
        blob = self.objects[uid]
        if (
            self._inventory[uid] != manifest
            or sha256(blob).hexdigest() != manifest.digest
        ):
            raise ValueError("manifest mismatch")
        key = unseal(self._master, self._keys[uid], uid)
        payload = unseal(AESGCM(key), blob, uid)
        if sha256(payload).hexdigest() != manifest.commitment:
            raise ValueError("commitment mismatch")
        return payload[:32], payload[32:]

    def rotate(self):
        new = AESGCM(token_bytes(32))
        self._keys = {
            uid: seal(new, unseal(self._master, blob, uid), uid)
            for uid, blob in self._keys.items()
        }
        self._master = new

    def revoke(self, uid):
        del self._keys[uid]
