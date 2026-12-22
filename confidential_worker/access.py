"""Local policy enforcement after a trusted external verifier signs its verdict.
This module cannot validate a hardware quote or protect a compromised host.
"""

from dataclasses import dataclass
from secrets import token_hex
from time import time
from threading import Lock
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from protocol import encode
from storage import Manifest


@dataclass(frozen=True)
class Grant:
    customer: str
    manifest: Manifest
    expires: int
    mode: str

    def message(self):
        return b"rf.license.v1" + encode(self)


@dataclass(frozen=True)
class Quote:
    nonce: str
    measurement: str
    issued: int
    grant: Grant

    def message(self):
        return b"rf.verdict.v1" + encode(self)


class Broker:
    def __init__(self, vault, attester, issuer, measurement, clock=time):
        self.vault = vault
        self.attester = attester
        self.issuer = issuer
        self.measurement = measurement
        self.clock = clock
        self.pending = {}
        self.lock = Lock()
        self.revoked = set()

    def challenge(self):
        with self.lock:
            now = self.clock()
            self.pending = {k: v for k, v in self.pending.items() if now - v < 60}
            if len(self.pending) >= 1000:
                raise ValueError("busy")
            nonce = token_hex(32)
            self.pending[nonce] = now
            return nonce

    def revoke(self, grant):
        with self.lock:
            self.revoked.add(grant)

    def access(self, q, verdict, license_signature, proof):
        return self._authorized("download", q, verdict, license_signature, proof)

    def train(self, q, verdict, license_signature, proof):
        from training import experiment
        from protocol import decode, Unit
        from secrets import token_bytes
        from benchmarks import generate
        from verifier import verify

        data = self._authorized("train", q, verdict, license_signature, proof)
        package = decode(data)
        if not 1 <= len(package.units) <= 8:
            raise ValueError("unsupported package")
        controls = []
        for i in range(len(package.units)):
            statement = f"{i + 1} + 1 = {i + 2}"
            controls.append(Unit(f"control{i}", statement, "rfl", statement))
        bank = generate(token_bytes(32), package.epoch, 4)[1]
        verify(package.units)
        verify(controls + bank)
        result = experiment(package.units, controls, bank, 24, 8)
        return {
            "fits": len(result.costs),
            "paired_error_reduction": round(float(result.delta) / 1e6, 2),
        }

    def _authorized(self, mode, q, verdict, license_signature, proof):
        g = q.grant
        if g.mode != mode:
            raise ValueError("wrong license")
        self.attester.verify(verdict, q.message())
        self.issuer.verify(license_signature, g.message())
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(g.customer)).verify(
            proof, q.message()
        )
        with self.lock:
            now = self.clock()
            start = self.pending.pop(q.nonce, None)
            if (
                start is None
                or q.measurement != self.measurement
                or not self.measurement
                or type(q.issued) is not int
                or not int(start) <= q.issued <= now < start + 60
                or type(g.expires) is not int
                or now >= g.expires
                or g in self.revoked
            ):
                raise ValueError("denied")
            return self.vault.read(g.manifest)
