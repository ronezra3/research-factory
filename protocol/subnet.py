"""Bittensor 11.3.16 offline intents. No wallet or network access."""

from collections import Counter
from hashlib import sha256
from bittensor.intents import SetChannelCommitment, SetWeights
from protocol import encode


def check_id(uid):
    if type(uid) is not int or not 0 <= uid <= 65535:
        raise ValueError("invalid subnet or participant id")


def commitment(netuid, epoch, manifest):
    check_id(netuid)
    if type(epoch) is not int or not 0 <= epoch < 2**64:
        raise ValueError("epoch")
    digest = sha256(b"rf.manifest.v1" + encode(manifest)).hexdigest()
    return SetChannelCommitment(
        netuid=netuid, data=f"rf1:{epoch}:{digest}", max_burn_tao=0
    )


def weights(netuid, rewards, active):
    check_id(netuid)
    totals = Counter()
    for unit, weight in rewards.weights.items():
        if unit not in active or type(weight) is not int or weight <= 0:
            raise ValueError("invalid active weight")
        uid = active[unit]
        check_id(uid)
        totals[uid] += weight
    if not totals:
        raise ValueError("abstain")
    order = sorted(totals)
    total = sum(totals.values())
    return SetWeights(
        netuid=netuid,
        uids=order,
        weights=[totals[i] / total for i in order],
        version_key=1,
    )
