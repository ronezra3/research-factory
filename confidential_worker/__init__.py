"""Local simulation. This process is trusted and can read all inputs."""

from hashlib import sha256

from protocol import Queue, Receipt, decode, encode
from verifier import Registry


class Worker:
    def __init__(self, policy, signature, authority, vault, signer, registry=None):
        self.registry = registry if registry is not None else Registry()
        self.queue = Queue(
            policy, signature, authority, [u.name for u in self.registry.units]
        )
        self.vault = vault
        self.signer = signer
        self.manifests = {}

    def admit(self, manifest):
        data = self.vault.read(manifest)
        if len(data) > self.queue.policy.size:
            raise ValueError("oversize")
        package = decode(data)
        self.queue.submit(package)
        self.manifests[package.miner] = manifest

    def evaluate(self):
        package = self.queue.take()
        manifest = self.manifests.pop(package.miner)
        policy = self.queue.policy
        results = self.registry.accept(package.units, policy.seconds)
        receipt = Receipt(
            sha256(policy.message()).hexdigest(),
            sha256(encode(manifest)).hexdigest(),
            len(results),
            sum(r.graph_matches for r in results.values()),
            sum(bool(r.library_matches or r.instances) for r in results.values()),
        )
        return receipt, self.signer.sign(receipt.message())
