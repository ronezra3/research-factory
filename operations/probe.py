"""Read the testnet tip without a wallet."""

from bittensor import Subtensor


def probe():
    chain = Subtensor(network="test")
    try:
        chain.connect()
        print("Finalized testnet block", chain.finalized_block)
    finally:
        chain.close()


if __name__ == "__main__":
    probe()
