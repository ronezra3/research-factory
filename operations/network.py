"""Signed miner commitments. Bind to loopback behind an authenticated TLS proxy."""

from contextlib import contextmanager, closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlsplit
from threading import Thread
import sqlite3
import json
import re
from cryptography.exceptions import InvalidSignature


def message(epoch, miner, digest):
    if (
        type(epoch) is not int
        or not 0 <= epoch < 2**63
        or not all(re.fullmatch("[a-f0-9]{64}", x) for x in (miner, digest))
    ):
        raise ValueError("invalid commitment")
    return f"rf.peer.v1|{epoch}|{miner}|{digest}".encode()


class Node:
    def __init__(self, path, epoch, miners, key):
        self.path, self.epoch, self.key = path, epoch, key
        self.miners = {m.public_bytes_raw().hex(): m for m in miners}
        with closing(sqlite3.connect(path)) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS admissions(epoch INTEGER,miner TEXT,digest TEXT,sig TEXT,PRIMARY KEY(epoch,miner),UNIQUE(epoch,digest))"
            )

    def accept(self, epoch, miner, digest, signature):
        data = message(epoch, miner, digest)
        if epoch != self.epoch or miner not in self.miners:
            raise ValueError("unauthorized")
        self.miners[miner].verify(bytes.fromhex(signature), data)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT OR IGNORE INTO admissions VALUES(?,?,?,?)",
                (epoch, miner, digest, signature),
            )
            if db.execute(
                "SELECT digest FROM admissions WHERE epoch=? AND miner=?",
                (epoch, miner),
            ).fetchone() != (digest,):
                raise ValueError("conflict")
        return self.key.sign(b"receipt|" + data)


def server(node, port=0):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(3)
            super().setup()

        def log_message(self, *args):
            pass

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", 0))
                if (
                    self.path != "/v1/commit"
                    or not 1 <= n <= 1024
                    or self.headers.get("Transfer-Encoding")
                ):
                    raise ValueError()
                out = node.accept(**json.loads(self.rfile.read(n)))
            except (TypeError, ValueError, InvalidSignature, RecursionError):
                self.send_error(400)
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    return HTTPServer(("127.0.0.1", port), Handler)


@contextmanager
def serve(node):
    with server(node) as http:
        thread = Thread(target=http.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}"
        finally:
            http.shutdown()
            thread.join()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def submit(url, epoch, key, digest, validator):
    endpoint = urlsplit(url)
    if endpoint.scheme != "https" and not (
        endpoint.scheme == "http" and endpoint.hostname == "127.0.0.1"
    ):
        raise ValueError("TLS required")
    miner = key.public_key().public_bytes_raw().hex()
    data = message(epoch, miner, digest)
    body = json.dumps(
        dict(epoch=epoch, miner=miner, digest=digest, signature=key.sign(data).hex())
    ).encode()
    try:
        with build_opener(NoRedirect()).open(
            Request(url + "/v1/commit", body), timeout=6
        ) as r:
            receipt = r.read(65)
    except HTTPError as e:
        raise ValueError("refused") from e
    validator.verify(receipt, b"receipt|" + data)
    return receipt


def quorum_submit(peers, threshold, epoch, key, digest):
    if type(threshold) is not int or not 2 <= threshold <= len(peers):
        raise ValueError("threshold")
    votes = {}
    for url, pub in peers.items():
        try:
            votes[pub.public_bytes_raw()] = submit(url, epoch, key, digest, pub)
        except (OSError, ValueError, InvalidSignature):
            continue
    if len(votes) < threshold:
        raise ValueError("insufficient independent receipts")
    return votes
