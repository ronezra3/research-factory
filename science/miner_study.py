"""Actual heuristic versus optimized discovery, independent oracle checks."""
from pathlib import Path
import json,random,statistics,time
from .lab import DOMAINS,make_problem,scientist,paper
from .domains import state
from .uplift import oracle
from .validator import Validator,problem_key
from .schema import dumps

def heuristic(d,p):
    if d=='algorithms':
        n=p['n'];es={(i,j):w for i,j,w in p['edges']}
        return [sum(es[(i,i+1)] for i in range(n-1))]
    if d=='physics':
        candidates=[[1,0,0],[0,1,0],[0,0,1],[1,1,1],[1,1,-1],[1,-1,1],[1,-1,-1]]
        return next((v for v in candidates if all(sum(v[i]*p['matrix'][i][j] for i in range(3))==v[j] for j in range(3))),None)
    if d=='biology':
        a,b=p['caps'];u,v=p['yield'];x=min(a,p['budget']);y=min(b,p['budget']-x);return [x*u+y*v]
    if d=='quantum':
        seq=[]
        for g in p['reference']:
            seq.append(g)
            if len(seq)>=2 and seq[-1]==seq[-2] and g!='S':seq=seq[:-2]
            if seq[-4:]==['S']*4:seq=seq[:-4]
        assert state(seq)==state(p['reference'])
        return [len(seq)]

def target(d,c):
    r=c['result']
    return {'algorithms':lambda:[r['cost']],'physics':lambda:r['invariant'],
            'biology':lambda:[r['objective']],'quantum':lambda:[len(r['circuit'])]}[d]()

def run(n=500):
    stats=[];portfolio=[]
    for d in DOMAINS:
        base=12000000;fast=0;optimized=0;verified=0;slow_ns=[];fast_ns=[];gains=[];gaps=[]
        for i in range(n):
            p=make_problem(d,base+i);truth=oracle(d,p)
            t=time.perf_counter_ns();h=heuristic(d,p);fast_ns.append(time.perf_counter_ns()-t)
            t=time.perf_counter_ns();c=scientist(d,p);slow_ns.append(time.perf_counter_ns()-t)
            value=target(d,c);fast+=h==truth;optimized+=value==truth
            v=Validator(4,approved=[problem_key(d,p)]).evaluate(dumps(paper([c])))
            verified+=v.status=='verified';gains.append(c['declared_gain'])
            if d!='physics':gaps.append(abs(h[0]-truth[0]))
        stats.append({'domain':d,'problems':n,'heuristic_optimal':fast,'specialist_optimal':optimized,
            'specialist_verified':verified,'median_heuristic_us':statistics.median(fast_ns)/1000,
            'median_specialist_us':statistics.median(slow_ns)/1000,'mean_claim_gain':statistics.mean(gains),
            'mean_heuristic_gap':statistics.mean(gaps) if gaps else None})
    for i in range(n):
        cs=[scientist(d,make_problem(d,14000000+i)) for d in DOMAINS]
        approved=[problem_key(c['domain'],c['problem']) for c in cs]
        v=Validator(4,approved=approved).evaluate(dumps(paper(cs)))
        portfolio.append(v.claims if v.status=='verified' else 0)
    return {'specialists':stats,'multidisciplinary_papers':n,'multi_all_four_verified':sum(x==4 for x in portfolio),'multi_verified_claims':sum(portfolio),
            'note':'Generalist is a dispatcher over specialist search engines, not an independently trained LLM. Heuristic is a genuine cheap search, not a malicious miner.'}
if __name__=='__main__':
    r=run();Path('results/science-v2-miners.json').write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r,indent=2))
