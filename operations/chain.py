"""Explicit testnet-only broadcast. Callers supply a locally unlocked signer."""

from bittensor import Subtensor
from protocol.subnet import commitment, weights
from validator.epoch import quorum
from royalties.rewards import Rewards


def weight_intent(netuid, decision, votes, validators, threshold):
    quorum(decision, votes, validators, threshold)
    active = dict(decision.allocations)
    if len(active) != len(decision.allocations) or any(
        type(n) is not int or n < 0 for n in active.values()
    ):
        raise ValueError("allocations")
    scores = {uid: n for uid, n in active.items() if n}
    return weights(
        netuid, Rewards(scores, {}, 0, decision.epoch), {k: k for k in scores}
    )


def broadcast(intent, wallet, roster, *, confirm=False):
    from bittensor.intents import SetWeights, SetChannelCommitment

    if confirm is not True or not isinstance(
        intent, (SetWeights, SetChannelCommitment)
    ):
        raise ValueError("explicit testnet confirmation required")
    chain = Subtensor(network="test")
    try:
        chain.connect()
        block = chain.finalized_block

        def uid(address):
            result = chain.query(
                ("SubtensorModule", "Uids"), [intent.netuid, address], block=block
            )
            if type(result) is not int:
                raise ValueError("unregistered hotkey")
            return result

        signer = uid(wallet.hotkeypub.ss58_address)
        if isinstance(intent, SetWeights):
            if not chain.query(
                ("SubtensorModule", "ValidatorPermit"), [intent.netuid], block=block
            )[signer]:
                raise ValueError("validator permit required")
            if set(intent.uids) != set(roster) or any(
                uid(addr) != i for i, addr in roster.items()
            ):
                raise ValueError("stale recipients")
        elif intent.max_burn_tao.rao or not intent.data.startswith("rf1:"):
            raise ValueError("invalid commitment")
        result = chain.execute(
            intent,
            wallet,
            wait_for_inclusion=True,
            wait_for_finalization=True,
            retries=0,
        )
        if not result.success or not result.block_hash:
            raise RuntimeError("inspect chain before retry")
        return result.block_hash
    finally:
        chain.close()


def publish(netuid, epoch, manifest, wallet, *, confirm=False):
    return broadcast(commitment(netuid, epoch, manifest), wallet, {}, confirm=confirm)
