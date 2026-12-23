"""Bounded, non-executable, versioned research paper envelope."""
import json
import hashlib
from dataclasses import dataclass

@dataclass(frozen=True)
class Limits:
    bytes: int = 65536
    claims: int = 4
    nodes: int = 4096
    depth: int = 12
    text: int = 2048
    integer: int = 1000000
    work: int = 200000

def dumps(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def digest(x):
    return hashlib.sha256(dumps(x)).hexdigest()

def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError('duplicate_key')
        out[k]=v
    return out

def parse(raw, limits=Limits()):
    if not isinstance(raw, bytes) or len(raw)>limits.bytes: raise ValueError('bytes')
    def integer(s):
        if len(s)>8: raise ValueError('integer')
        return int(s)
    def invalid(s): raise ValueError('non_integer')
    try:
        obj=json.loads(raw, object_pairs_hook=_pairs, parse_int=integer,
                       parse_float=invalid, parse_constant=invalid)
    except (UnicodeError, RecursionError, json.JSONDecodeError) as e:
        raise ValueError('json') from e
    pending=[(obj,0)]; n=0
    while pending:
        v,d=pending.pop(); n+=1
        if n>limits.nodes or d>limits.depth: raise ValueError('structure_budget')
        if type(v) is dict:
            pending.extend((x,d+1) for x in v.values())
            pending.extend((x,d+1) for x in v.keys())
        elif type(v) is list: pending.extend((x,d+1) for x in v)
        elif type(v) is str:
            if len(v)>limits.text: raise ValueError('text_budget')
        elif type(v) is int:
            if abs(v)>limits.integer: raise ValueError('integer_budget')
        else: raise ValueError('type')
    return obj

def keys(obj, fields):
    if type(obj) is not dict or set(obj)!=set(fields.split()):
        raise ValueError('schema')

def bounded_int(v, lo, hi):
    if type(v) is not int or not lo<=v<=hi: raise ValueError('range')
    return v

def ints(xs, n, lo, hi):
    if type(xs) is not list or len(xs)!=n: raise ValueError('shape')
    return [bounded_int(x,lo,hi) for x in xs]

class Budget:
    def __init__(self, work): self.left=work; self.used=0
    def charge(self,n):
        if n>self.left: raise ValueError('work_budget')
        self.left-=n; self.used+=n
