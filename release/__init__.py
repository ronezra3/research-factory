"""Single-operator local release rehearsal. No public network writes."""

from math import ceil
from dataclasses import dataclass
from hashlib import sha256
from secrets import token_hex
from time import time
from cryptography.exceptions import InvalidSignature
from protocol import decode, encode
from storage import Manifest


@dataclass(frozen=True)
class Freeze:
    cohort: str
    objects: tuple[Manifest, ...]
    expires: int
    nonce: str
    signers: tuple[str, ...]
    threshold: int


class Cohort:
    def __init__(self, name, authority, keys, threshold, clock=time, days=90):
        self.keys = {k.public_bytes_raw().hex(): k for k in keys}
        if (
            not name
            or type(days) is not int
            or days < 1
            or type(threshold) is not int
            or not 2 <= threshold <= len(self.keys)
        ):
            raise ValueError("release policy")
        self.threshold = threshold
        self.clock = clock
        self.days = days
        self.name = name
        self.authority = authority
        self.objects = {}
        self.signatures = {}
        self.audit = []
        self.transition("OPEN")

    def transition(self, state):
        previous = self.audit[-1][0] if self.audit else b""
        event = f"{self.name}/{state}/{int(self.clock())}".encode()
        digest = sha256(previous + event).digest()
        self.audit.append((digest, event, self.authority.sign(b"rf.audit.v1" + digest)))
        self.state = state

    def require(self, state):
        if self.state != state:
            raise ValueError("wrong lifecycle state")

    def add(self, manifest):
        self.require("OPEN")
        if manifest.uid in self.objects:
            raise ValueError("duplicate")
        self.objects[manifest.uid] = manifest

    def close(self):
        self.require("OPEN")
        if not self.objects:
            raise ValueError("empty cohort")
        self.transition("CLOSED")

    def freeze(self):
        self.require("CLOSED")
        self.inventory = Freeze(
            self.name,
            tuple(self.objects[k] for k in sorted(self.objects)),
            ceil(self.clock()) + 86400 * self.days,
            token_hex(32),
            tuple(sorted(self.keys)),
            self.threshold,
        )
        self.signature = self.authority.sign(b"rf.freeze.v1" + encode(self.inventory))
        self.transition("FROZEN")
        self.transition("EMBARGOED")

    def payload(self):
        data = encode(self.inventory)
        self.authority.public_key().verify(self.signature, b"rf.freeze.v1" + data)
        if self.clock() < self.inventory.expires:
            raise ValueError("embargo active")
        return b"rf.approval.v1" + sha256(data + self.signature).digest()

    def propose(self):
        self.require("EMBARGOED")
        proposal = self.payload()
        self.transition("RELEASE_READY")
        self.transition("MANUAL_APPROVAL")
        return proposal

    def approve(self, signature):
        self.require("MANUAL_APPROVAL")
        payload = self.payload()
        for name in self.inventory.signers:
            try:
                self.keys[name].verify(signature, payload)
            except InvalidSignature:
                continue
            if name in self.signatures:
                raise ValueError("duplicate approval")
            self.signatures[name] = signature
            return
        raise ValueError("unauthorized")

    def publish(self, vault):
        self.require("MANUAL_APPROVAL")
        payload = self.payload()
        if len(self.signatures) < self.inventory.threshold:
            raise ValueError("missing approvals")
        for name, sig in self.signatures.items():
            if name not in self.inventory.signers:
                raise ValueError("unknown signer")
            self.keys[name].verify(sig, payload)
        opened = tuple(vault.open_for_release(m) for m in self.inventory.objects)
        packages = tuple(decode(raw) for _, raw in opened)
        salts = tuple(salt for salt, _ in opened)
        self.transition("PUBLISHED")
        return dict(
            manifest=self.inventory,
            signature=self.signature,
            approvals=dict(self.signatures),
            packages=packages,
            salts=salts,
            seal=self.authority.sign(
                b"rf.public.v1" + self.signature + self.audit[-1][0]
            ),
            audit=tuple(self.audit),
        )


def verify_bundle(bundle, authority, signers, threshold, cohort, now):
    manifest = bundle["manifest"]
    data = encode(manifest)
    signed = bundle["signature"]
    authority.verify(signed, b"rf.freeze.v1" + data)
    trusted = {k.public_bytes_raw().hex(): k for k in signers}
    if (
        manifest.cohort != cohort
        or now < manifest.expires
        or threshold < 2
        or manifest.threshold != threshold
        or manifest.signers != tuple(sorted(trusted))
        or len(bundle["approvals"]) < threshold
        or not manifest.objects
    ):
        raise ValueError("release policy")
    for name, sig in bundle["approvals"].items():
        if name not in trusted:
            raise ValueError("unknown signer")
        trusted[name].verify(sig, b"rf.approval.v1" + sha256(data + signed).digest())
    for obj, salt, package in zip(
        manifest.objects, bundle["salts"], bundle["packages"], strict=True
    ):
        if (
            len(salt) != 32
            or sha256(salt + encode(package)).hexdigest() != obj.commitment
        ):
            raise ValueError("wrong plaintext")
    previous = b""
    states = (
        "OPEN CLOSED FROZEN EMBARGOED RELEASE_READY MANUAL_APPROVAL PUBLISHED".split()
    )
    for state, (digest, event, sig) in zip(states, bundle["audit"], strict=True):
        if (
            not event.startswith(f"{cohort}/{state}/".encode())
            or sha256(previous + event).digest() != digest
        ):
            raise ValueError("invalid audit")
        authority.verify(sig, b"rf.audit.v1" + digest)
        previous = digest
    authority.verify(bundle["seal"], b"rf.public.v1" + signed + previous)
    return True
