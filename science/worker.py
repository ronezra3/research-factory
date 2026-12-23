"""Private worker adapter for the existing encrypted object-store interface.
The local process is NOT a TEE. Only aggregate signed receipts leave this API.
"""
from dataclasses import dataclass,asdict
from threading import Lock
from .schema import dumps,digest,Limits,bounded_int
from .validator import Validator

@dataclass(frozen=True)
class Policy:
    epoch: int
    approved_root: str
    known_root: str
    limits: Limits=Limits()
    version: int=2
    def message(self):return b'rf.science.policy.v2|'+dumps(asdict(self))

def root(items):return digest(sorted(set(items)))
def manifest_hash(manifest):return digest(asdict(manifest))
def submission_message(policy,manifest,miner):
    return b'rf.science.submit.v2|'+dumps([digest(asdict(policy)),manifest_hash(manifest),miner])

@dataclass(frozen=True)
class Receipt:
    policy_hash: str
    manifest_hash: str
    miner: str
    status: str
    verified_claims: int
    payout: int=0
    version: int=2
    def message(self):return b'rf.science.receipt.v2|'+dumps(asdict(self))

def verify_receipt(r,signature,worker_public,policy,manifest,miner):
    worker_public.verify(signature,r.message())
    if (r.policy_hash!=digest(asdict(policy)) or r.manifest_hash!=manifest_hash(manifest)
        or r.miner!=miner or r.version!=2 or r.payout!=0
        or r.status not in ('verified','rejected','duplicate','unanchored')
        or type(r.verified_claims) is not int
        or not 0<=r.verified_claims<=policy.limits.claims or (r.status!='verified' and r.verified_claims)):
        raise ValueError('context')
    return r

class PrivateWorker:
    def __init__(self,policy,signature,authority,miner_keys,worker_key,vault,approved,known=()):
        authority.verify(signature,policy.message())
        bounded_int(policy.epoch,0,2**63-1)
        if policy.version!=2 or policy.approved_root!=root(approved) or policy.known_root!=root(known):
            raise ValueError('policy_context')
        if any(type(v) is not int or v<1 or v>asdict(Limits())[k] for k,v in asdict(policy.limits).items()):
            raise ValueError('limits')
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        public=[k.public_bytes(Encoding.Raw,PublicFormat.Raw) for k in miner_keys.values()]
        if len(set(public))!=len(public):raise ValueError('identity')
        self.policy=policy;self.miner_keys=dict(miner_keys);self.key=worker_key;self.vault=vault
        self.validator=Validator(4,policy.limits,known,approved);self.used=set();self.lock=Lock()

    def evaluate(self,miner,manifest,signature):
        # The worker, under validator policy, owns decryption; validators never see plaintext.
        self.miner_keys[miner].verify(signature,submission_message(self.policy,manifest,miner))
        with self.lock:
            if miner in self.used:raise ValueError('epoch_quota')
            self.used.add(miner)
            raw=self.vault.read(manifest)
            e=self.validator.evaluate(raw)
            r=Receipt(digest(asdict(self.policy)),manifest_hash(manifest),miner,e.status,
                      e.claims if e.status=='verified' else 0)
            return r,self.key.sign(r.message())
