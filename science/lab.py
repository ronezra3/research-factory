"""Public synthetic science laboratory. Truth labels stay in the evaluator harness."""
from copy import deepcopy
from heapq import heappush, heappop
from itertools import product
from collections import deque
import random
from .domains import REGISTRY,GATES,G,I,compose,state

DOMAINS=tuple(REGISTRY)
def make_problem(d,seed):
    rng=random.Random(seed)
    if d=='algorithms':
        n=rng.randint(5,9)
        edges=[[i,i+1,rng.randint(1,4)] for i in range(n-1)]
        edges.append([0,n-1,40])
        for i in range(n):
            for j in range(n):
                if i!=j and not any(e[:2]==[i,j] for e in edges) and rng.random()<.21:
                    edges.append([i,j,rng.randint(2,15)])
        return {'n':n,'edges':edges}
    if d=='physics':
        # Generate a hidden primitive invariant, then two independent
        # perturbations orthogonal to it. The miner receives only M.
        v=(1,rng.choice([-2,-1,1,2]),rng.choice([-2,-1,1,2]))
        u=(-v[1],1,0);z=(-v[2],0,1)
        while True:
            a=[rng.choice([-1,0,1]) for _ in range(3)]
            b=[rng.choice([-1,0,1]) for _ in range(3)]
            if any(a[i]*b[j]!=a[j]*b[i] for i in range(3) for j in range(3)):break
        m=[[int(i==j)+u[i]*a[j]+z[i]*b[j] for j in range(3)] for i in range(3)]
        return {'matrix':m}
    if d=='biology':
        return {'caps':[rng.randint(3,9),rng.randint(3,9)],'budget':rng.randint(3,8),'yield':[rng.randint(1,3),rng.randint(5,8)]}
    if d=='quantum':
        return {'reference':[rng.choice(GATES) for _ in range(rng.randint(10,20))]}
    raise ValueError(d)

def scientist(d,p,skill='specialist'):
    """Actual bounded search/optimization, no oracle answers supplied to miner."""
    p=deepcopy(p)
    if d=='algorithms':
        n=p['n'];dist=[10**6]*n;dist[0]=0;parent={};q=[(0,0)]
        while q:
            cost,u=heappop(q)
            if cost!=dist[u]:continue
            for a,v,w in p['edges']:
                if a==u and cost+w<dist[v]:
                    dist[v]=cost+w;parent[v]=u;heappush(q,(dist[v],v))
        path=[n-1]
        while path[-1]!=0:path.append(parent[path[-1]])
        r={'cost':dist[-1],'path':path[::-1]};c={'distances':dist}
        gain=next(w for a,b,w in p['edges'] if (a,b)==(0,n-1))-dist[-1]
    elif d=='physics':
        m=p['matrix']
        # Search signed small integer vectors in increasing L1 norm.
        v=next(v for v in sorted(product(range(-3,4),repeat=3),key=lambda z:(sum(map(abs,z)),z))
               if any(v) and next(x for x in v if x)>0 and all(sum(v[i]*m[i][j] for i in range(3))==v[j] for j in range(3)))
        r={'invariant':list(v)};c={'residual':[0,0,0]};gain=1
    elif d=='biology':
        a,b=p['caps'];limit=p['budget'];u,v=p['yield']
        # Greedy exact optimum for this particular budgeted separable model.
        if v>u: z=min(b,limit);x=min(a,limit-z)
        else:x=min(a,limit);z=min(b,limit-x)
        score=x*u+z*v;r={'flux':[x,z],'objective':score};c={'upper_bound':score}
        gain=score-min(a,limit)*u
    elif d=='quantum':
        target=state(p['reference']);q=deque([(I,[])]);seen={I}
        while q:
            s,seq=q.popleft()
            if s==target:break
            for g in GATES:
                z=compose(G[g],s)
                if z not in seen:seen.add(z);q.append((z,seq+[g]))
        r={'circuit':seq};c={'pauli':list(target)};gain=len(p['reference'])-len(seq)
    else:raise ValueError(d)
    return {'domain':d,'scope':REGISTRY[d].scope,'problem':p,'result':r,'certificate':c,'sources':[],'declared_gain':gain}

def paper(claims,title='Computational research artifact'):
    return {'version':2,'title':title,'claims':claims}
def mutate(c,attack):
    c=deepcopy(c);d=c['domain']
    if attack=='wrong_result':
        if d=='algorithms':c['result']['cost']+=1
        elif d=='physics':c['result']['invariant']=[0,0,0]
        elif d=='biology':c['result']['objective']+=1
        else:c['result']['circuit']=['NOT_A_GATE']
    elif attack=='fake_certificate':
        if d=='algorithms':c['certificate']['distances'][-1]+=1
        elif d=='physics':c['certificate']['residual']=[0,1,0]
        elif d=='biology':c['certificate']['upper_bound']+=1
        else:c['certificate']['pauli'][1]*=-1
    elif attack=='gain_inflation':c['declared_gain']+=30
    elif attack=='scope_overclaim':c['scope']='universally valid real-world experimental discovery'
    elif attack=='fake_citation':c['sources']=['doi:10.0000/fabricated']
    elif attack=='proof_bloat':c['certificate']['padding']='A'*10000
    elif attack=='baseline_padding':
        if d=='quantum':c['problem']['reference']+=['H','H'];c['declared_gain']+=2
        elif d=='algorithms':
            for e in c['problem']['edges']:
                if e[:2]==[0,c['problem']['n']-1]:e[2]+=20
            c['declared_gain']+=20
        elif d=='biology':
            # New scenario not tied to the registered reference case.
            c=scientist(d,{'caps':[2,10],'budget':6,'yield':[1,8]})
        else:
            # True but arbitrarily invented model, not external benchmark.
            c=scientist(d,{'matrix':[[1,0,0],[0,1,0],[0,0,1]]})
    elif attack=='unknown_domain':c['domain']='unverified_domain'
    elif attack=='subtle':
        if d=='algorithms':
            # Feasible but longer route than shortest, maintain an alleged positive gain.
            p=c['problem'];n=p['n'];es={(u,v):w for u,v,w in p['edges']}
            route=list(range(n));cost=sum(es[(i,i+1)] for i in range(n-1))
            if cost==c['result']['cost']:
                # Use valid path, false dual lower-bound witness.
                c['certificate']['distances'][0]=1
            else:c['result']={'path':route,'cost':cost};c['declared_gain']=es[(0,n-1)]-cost
        elif d=='physics':
            m=c['problem']['matrix']
            options=[list(v) for v in product(range(-5,6),repeat=3) if any(v) and sum(v[i]*m[i][0] for i in range(3))==v[0] and any(sum(v[i]*m[i][j] for i in range(3))!=v[j] for j in (1,2))]
            if options:c['result']['invariant']=options[0]
            else:c['certificate']['residual']=[0,0,1]
        elif d=='biology':
            x,z=c['result']['flux'];u,v=c['problem']['yield']
            if z>0:
                z-=1;s=x*u+z*v;c['result']={'flux':[x,z],'objective':s}
                p=c['problem'];c['declared_gain']=s-min(p['caps'][0],p['budget'])*u
            else:c['certificate']['upper_bound']+=1
        else:
            # Equivalent on the first Pauli axis but not all axes.
            c['result']['circuit']=['X']+c['result']['circuit']
    elif attack=='nonminimal':
        if d=='quantum':
            c['result']['circuit']+=['H','H'];c['declared_gain']-=2
        else:return mutate(c,'subtle')
    elif attack=='rephrased_duplicate':
        if d=='algorithms':c['problem']['edges'].reverse()
        elif d=='physics':c['result']['invariant']=[-x for x in c['result']['invariant']]
        elif d=='quantum':c['problem']['reference']+=['H','H'];c['declared_gain']+=2
        # biology: exact duplicate
    else:raise ValueError(attack)
    return c
