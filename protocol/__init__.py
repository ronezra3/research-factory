import json
from collections import deque
from dataclasses import asdict, dataclass
from hashlib import sha256
from threading import Lock


def encode(value):
    return json.dumps(
        asdict(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


@dataclass(frozen=True)
class Policy:
    epoch: int
    version: int = 1
    units: int = 8
    tokens: int = 16384
    size: int = 262144
    edges: int = 128
    capacity: int = 100
    seconds: int = 30
    training_steps: int = 100
    benchmark_steps: int = 100
    royalty_bps: int = 3000

    def message(self):
        return b"rf.policy.v1|" + encode(self)

    def sign(self, key):
        return key.sign(self.message())


@dataclass(frozen=True)
class Unit:
    name: str
    statement: str
    proof: str
    training: str
    dependencies: tuple[str, ...] = ()
    inspiration: tuple[str, ...] = ()

    @property
    def uid(self):
        return sha256(b"rf.unit.v1|" + encode(self)).hexdigest()


@dataclass(frozen=True)
class Package:
    miner: str
    epoch: int
    license: str
    author: str
    units: tuple[Unit, ...]
    version: int = 1


class Queue:
    def __init__(self, policy, signature, authority, known=()):
        authority.verify(signature, policy.message())
        if (
            policy.version != 1
            or policy.royalty_bps > 10000
            or any(
                type(v) is not int
                or v < (0 if k in ("epoch", "royalty_bps", "edges") else 1)
                for k, v in asdict(policy).items()
            )
        ):
            raise ValueError("invalid policy")
        self.known = tuple(known)
        self.policy = policy
        self.pending = deque()
        self.miners = set()
        self.seen = set()
        self.lock = Lock()

    def submit(self, package):
        with self.lock:
            if package.miner in self.miners:
                raise ValueError("epoch quota")
            if len(self.pending) >= self.policy.capacity:
                raise ValueError("queue full")
            validate(package, self.policy, self.known)
            ids = {u.uid for u in package.units}
            if ids.intersection(self.seen):
                raise ValueError("duplicate unit")
            self.seen.update(ids)
            self.miners.add(package.miner)
            self.pending.append(package)

    def take(self):
        with self.lock:
            return self.pending.popleft()


def ordered(units, known=()):
    import re
    from graphlib import TopologicalSorter

    index = {u.name: u for u in units}
    names = set(index) | set(known)
    if len(index) != len(units) or set(index).intersection(known):
        raise ValueError("duplicate identifier")
    graph = TopologicalSorter()
    for u in units:
        if not re.fullmatch("[a-z][A-Za-z0-9_]{0,63}", u.name):
            raise ValueError("identifier")
        if len(set(u.dependencies)) != len(u.dependencies) or not names.issuperset(
            u.dependencies
        ):
            raise ValueError("dependency")
        graph.add(u.name, *u.dependencies)
    return tuple(index[n] for n in graph.static_order() if n in index)


def validate(package, policy, known=()):
    if (
        type(package.epoch) is not int
        or package.epoch != policy.epoch
        or type(package.version) is not int
        or package.version != 1
        or type(package.units) is not tuple
        or not 1 <= len(package.units) <= policy.units
    ):
        raise ValueError("schema or epoch")
    fields = [package.author, package.miner, package.license]
    for u in package.units:
        if (
            type(u) is not Unit
            or type(u.dependencies) is not tuple
            or type(u.inspiration) is not tuple
        ):
            raise ValueError("unit schema")
        fields.extend(
            (u.name, u.statement, u.proof, u.training, *u.dependencies, *u.inspiration)
        )
    if any(type(s) is not str or not s.strip() for s in fields):
        raise ValueError("required text")
    if (
        len(encode(package)) > policy.size
        or sum(len(u.training.encode()) for u in package.units) > policy.tokens
        or sum(len(u.dependencies) + len(u.inspiration) for u in package.units)
        > policy.edges
    ):
        raise ValueError("budget")
    return ordered(package.units, known)


def decode(data):
    obj = json.loads(data)
    units = obj.pop("units")
    for u in units:
        for field in ("dependencies", "inspiration"):
            if not isinstance(u[field], list):
                raise ValueError("invalid edges")
            u[field] = tuple(u[field])
    package = Package(**obj, units=tuple(Unit(**u) for u in units))
    if encode(package) != data:
        raise ValueError("noncanonical")
    return package


@dataclass(frozen=True)
class Receipt:
    policy_hash: str
    manifest_hash: str
    verified: int
    matching_graphs: int
    library_matches: int
    version: int = 1

    def message(self):
        return b"rf.verification.v1|" + encode(self)
