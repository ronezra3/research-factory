"""Trusted checkers: exact integers on bounded mathematical models.
All inputs are data. No submitted executable code, imports, or free-text proofs.
"""
from itertools import product
from collections import deque
from dataclasses import dataclass
from .schema import keys, bounded_int, ints, digest

GATES=('H','S','X','Z')
# Signed Pauli permutations, actions on X,Y,Z; exact up to global phase.
I=(1,2,3)
G={'H':(3,-2,1),'S':(2,-1,3),'X':(1,-2,-3),'Z':(-1,-2,3)}
def compose(a,b):
    return tuple((1 if x>0 else -1)*a[abs(x)-1] for x in b)
def state(seq):
    s=I
    for g in seq: s=compose(G[g],s)
    return s
def sequences_upto(k):
    for n in range(k+1):
        yield from product(GATES,repeat=n)

def quantum_dist(target,b):
    q=deque([(I,0)]); seen={I}
    while q:
        s,d=q.popleft(); b.charge(1)
        if s==target:return d
        for g in GATES:
            t=compose(G[g],s)
            if t not in seen:seen.add(t);q.append((t,d+1))
    raise ValueError('unreachable')

def _graph(p):
    keys(p,'n edges')
    n=bounded_int(p['n'],3,20)
    if type(p['edges']) is not list or not 1<=len(p['edges'])<=n*(n-1):raise ValueError('edge_count')
    edges=[ints(e,3,0,100) for e in p['edges']]
    if any(u>=n or v>=n or u==v or w<1 for u,v,w in edges):raise ValueError('edge')
    if len({(u,v) for u,v,w in edges})!=len(edges):raise ValueError('parallel')
    return n,edges

def graph_check(p,r,c,b,strict):
    n,es=_graph(p); keys(r,'cost path'); keys(c,'distances')
    path=r['path']
    if type(path) is not list or not 2<=len(path)<=n or len(set(path))!=len(path):raise ValueError('path')
    ints(path,len(path),0,n-1)
    if path[0]!=0 or path[-1]!=n-1:raise ValueError('endpoints')
    weights={(u,v):w for u,v,w in es}
    b.charge(len(es)+len(path))
    actual=sum(weights.get((u,v),1000000) for u,v in zip(path,path[1:]))
    if actual!=bounded_int(r['cost'],1,2000):raise ValueError('cost')
    # Direct path is the independently fixed reference method.
    baseline=weights.get((0,n-1))
    if baseline is None:raise ValueError('baseline_missing')
    if strict:
        d=ints(c['distances'],n,0,2000)
        if d[0]!=0 or d[-1]!=actual or any(d[v]>d[u]+w for u,v,w in es):raise ValueError('dual_certificate')
    return baseline-actual

def _physics(p):
    keys(p,'matrix')
    if type(p['matrix']) is not list or len(p['matrix'])!=3:raise ValueError('matrix')
    return [ints(row,3,-5,5) for row in p['matrix']]
def physics_check(p,r,c,b,strict):
    m=_physics(p); keys(r,'invariant');keys(c,'residual')
    v=ints(r['invariant'],3,-8,8)
    if not any(v):raise ValueError('zero_invariant')
    b.charge(9)
    residual=[sum(v[i]*m[i][j] for i in range(3))-v[j] for j in range(3)]
    claimed=ints(c['residual'],3,0,0)
    if strict:
        if residual!=claimed:raise ValueError('invariant_identity')
    elif residual[0]!=0:raise ValueError('sample_identity')
    # One verified independent linear conservation law, not a physical experiment.
    return 1

def _biology(p):
    keys(p,'caps budget yield')
    caps=ints(p['caps'],2,1,12); budget=bounded_int(p['budget'],1,24)
    yields=ints(p['yield'],2,1,8)
    return caps,budget,yields
def biology_check(p,r,c,b,strict):
    caps,cap,y=_biology(p);keys(r,'flux objective');keys(c,'upper_bound')
    x=ints(r['flux'],2,0,12); score=bounded_int(r['objective'],0,192)
    b.charge(2)
    if any(x[i]>caps[i] for i in range(2)) or sum(x)>cap or sum(x[i]*y[i] for i in range(2))!=score:raise ValueError('flux_feasibility')
    baseline=min(caps[0],cap)*y[0]
    if strict:
        b.charge((caps[0]+1)*(caps[1]+1))
        opt=max(a*y[0]+z*y[1] for a in range(caps[0]+1) for z in range(caps[1]+1) if a+z<=cap)
        if score!=opt or c['upper_bound']!=opt:raise ValueError('nonoptimal_flux')
    return score-baseline

def _quantum(p):
    keys(p,'reference')
    ref=p['reference']
    if type(ref) is not list or not 1<=len(ref)<=32 or any(g not in GATES for g in ref):raise ValueError('gate')
    return ref
def quantum_check(p,r,c,b,strict):
    ref=_quantum(p);keys(r,'circuit');keys(c,'pauli')
    seq=r['circuit']
    if type(seq) is not list or len(seq)>32 or any(g not in GATES for g in seq):raise ValueError('gate')
    b.charge(len(ref)+len(seq)+1)
    target=state(ref);out=state(seq); cert=tuple(ints(c['pauli'],3,-3,3))
    if strict:
        if out!=target or cert!=target:raise ValueError('quantum_equivalence')
        if len(seq)!=quantum_dist(target,b):raise ValueError('quantum_nonminimal')
    elif out[0]!=target[0]:raise ValueError('sample_pauli')
    return len(ref)-len(seq)

@dataclass(frozen=True)
class Checker:
    scope: str
    verify: object

REGISTRY={
'algorithms':Checker('finite weighted directed graph; source 0 to sink n-1',graph_check),
'physics':Checker('linear discrete-time model; exact symbolic invariant only',physics_check),
'biology':Checker('abstract integer two-flux resource model; no biological efficacy claim',biology_check),
'quantum':Checker('single-qubit Clifford circuit equivalence up to global phase',quantum_check),
}
def canonical(domain,p,r):
    # Normalize only supported semantic equivalences; never claim global novelty.
    if domain=='algorithms':
        p={'n':p['n'],'edges':sorted(p['edges'])};r={}
    elif domain=='physics':
        from math import gcd
        v=r['invariant'];g=gcd(*v)
        v=[x//g for x in v]
        if next(x for x in v if x)!=abs(next(x for x in v if x)):v=[-x for x in v]
        r={'invariant':v}
    elif domain=='biology':r={}
    elif domain=='quantum':
        p={'target':list(state(p['reference']))};r={}
    return digest([domain,p,r])
