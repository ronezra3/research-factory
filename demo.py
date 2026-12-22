"""Public fixtures only. No economic evaluation."""

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from confidential_worker import Worker
from miner import submit
from protocol import Package, Policy, Unit
from storage import Vault
from validator import check


def main():
    authority = Ed25519PrivateKey.generate()
    signer = Ed25519PrivateKey.generate()
    policy = Policy(1)
    vault = Vault({})
    worker = Worker(
        policy, policy.sign(authority), authority.public_key(), vault, signer
    )
    units = (
        Unit("forward", "n + 1 = 1 + n", "Nat.add_comm n 1", "Move one to the left"),
        Unit(
            "reverse",
            "1 + n = n + 1",
            "Eq.symm (RF.forward n)",
            "Reverse equality",
            ("forward",),
        ),
    )
    package = Package("demo", 1, "CC0-1.0", "Example", units)
    obj = submit(vault, package)
    worker.admit(obj)
    receipt, sig = worker.evaluate()
    check(receipt, sig, signer.public_key(), policy, obj)
    print(receipt)
    print("Signature valid. Novelty and uplift unassessed. No rewards issued.")


if __name__ == "__main__":
    main()
