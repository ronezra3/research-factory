from hashlib import sha256

from protocol import encode


def check(receipt, signature, worker_key, policy, manifest):
    worker_key.verify(signature, receipt.message())
    if (
        receipt.version != 1
        or receipt.policy_hash != sha256(policy.message()).hexdigest()
        or receipt.manifest_hash != sha256(encode(manifest)).hexdigest()
        or not 1 <= receipt.verified <= policy.units
        or not 0 <= receipt.matching_graphs <= receipt.verified
        or not 0 <= receipt.library_matches <= receipt.verified
    ):
        raise ValueError("receipt context")
    return True
