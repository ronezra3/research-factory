"""Independent loopback validators using ephemeral public test identities."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from hashlib import sha256
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from operations.network import Node, serve, quorum_submit


def trial(size=100):
    miners = [Key.generate() for _ in range(size)]
    roster = [m.public_key() for m in miners]
    with TemporaryDirectory() as folder, ExitStack() as stack:
        peers = {}
        for i in range(3):
            key = Key.generate()
            node = Node(Path(folder) / str(i), 1, roster, key)
            peers[stack.enter_context(serve(node))] = key.public_key()

        def post(i, conflict=False):
            digest = sha256(f"{i}-{conflict}".encode()).hexdigest()
            return quorum_submit(peers, 2, 1, miners[i], digest)

        start = monotonic()
        with ThreadPoolExecutor(6) as pool:
            counts = [len(v) for v in pool.map(post, range(size))]
        elapsed = monotonic() - start
        refused = 0
        for i in range(size):
            try:
                post(i, True)
            except ValueError:
                refused += 1
        return dict(
            miners=size,
            receipts=sum(counts),
            seconds=round(elapsed, 3),
            conflicts_refused=refused,
        )


if __name__ == "__main__":
    print(trial())
