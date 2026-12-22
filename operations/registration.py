"""Read-only, unsigned testnet registration preview in integer rao."""

import argparse
import json
from bittensor import RegisterSubnet, Subtensor
from bittensor.wallet import Keypair
from bittensor._generated import runtime_apis


def preview(chain, cold, hot):
    signer = Keypair(ss58_address=cold)
    Keypair(ss58_address=hot)
    height = chain.finalized_block
    account = chain.query(("System", "Account"), [cold], block=height)
    state = account["data"] if account else {"free": 0, "frozen": 0}
    price = chain.runtime(
        runtime_apis.SubnetRegistrationRuntimeApi.get_network_registration_cost,
        [],
        block=height,
    )
    plan = chain.preflight(RegisterSubnet(hot), signer)
    fee = plan.estimated_fee
    if fee is None or plan.chain_error or plan.blocks:
        raise RuntimeError("incomplete or blocked preview")
    free = max(0, state["free"] - state["frozen"])
    return dict(
        network="test",
        block=height,
        available_rao=free,
        registration_rao=price,
        estimated_fee_rao=fee.rao,
        shortfall_rao=max(0, price + fee.rao - free),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cold")
    parser.add_argument("hot")
    args = parser.parse_args()
    chain = Subtensor(network="test")
    try:
        chain.connect()
        print(json.dumps(preview(chain, args.cold, args.hot)))
    finally:
        chain.close()
