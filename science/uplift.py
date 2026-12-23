"""Matched-size actual ridge training. Toy transfer only, not frontier LLM uplift.
Independent holdout oracle and control corpus; no payment.
"""
import argparse,json,statistics,random
from itertools import product
from pathlib import Path
import numpy as np
from .lab import DOMAINS,make_problem,scientist,mutate,paper
from .domains import state,GATES
from .schema import dumps
from .validator import Validator,problem_key

def oracle(d,p):
    if d=='algorithms':
        dist=[0]+[10**6]*(p['n']-1)
        for _ in range(p['n']-1):
            new=dist[:]
            for a,b,w in p['edges']:new[b]=min(new[b],dist[a]+w)
            dist=new
        return [dist[-1]]
    if d=='physics':
        m=p['matrix'];cols=[[m[i][j]-int(i==j) for i in range(3)] for j in range(3)]
        for a,b in product(cols,repeat=2):
            cross=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
            if any(cross):
                from math import gcd
                g=gcd(*cross);cross=[x//g for x in cross]
                if next(x for x in cross if x)<0:cross=[-x for x in cross]
                return cross
        raise ValueError('degenerate oracle')
    if d=='biology':
        a,b=p['caps'];u,v=p['yield'];cap=p['budget']
        return [max(x*u+y*v for x in range(a+1) for y in range(b+1) if x+y<=cap)]
    if d=='quantum':
        return [QDIST[state(p['reference'])]]
    raise ValueError(d)

QDIST={}
for k in range(7):
    for seq in product(GATES,repeat=k):QDIST.setdefault(state(seq),k)
assert len(QDIST)==24

def features(d,p):
    if d=='algorithms':
        a=np.zeros((9,9))
        for i,j,w in p['edges']:a[i,j]=w/40
        return [p['n']/9,*a.ravel()]
    if d=='physics':return np.array(p['matrix']).ravel()/5
    if d=='biology':return np.array([*p['caps'],p['budget'],*p['yield']])/12
    if d=='quantum':
        s=state(p['reference']);return [int(x==v) for x in s for v in (-3,-2,-1,1,2,3)]

def target(d,c):
    r=c['result']
    if d=='algorithms':return [r['cost']]
    if d=='physics':return r['invariant']
    if d=='biology':return [r['objective']]
    if d=='quantum':return [len(r['circuit'])]
def data(d,seeds):
    return [(p:=make_problem(d,s),scientist(d,p)) for s in seeds]
def fit_eval(d,pairs,test):
    X=np.array([features(d,p) for p,c in pairs],float);Y=np.array([target(d,c) for p,c in pairs],float)
    testX=np.array([features(d,p) for p in test],float);yt=np.array([oracle(d,p) for p in test],float)
    X=np.column_stack([np.ones(len(X)),X]);testX=np.column_stack([np.ones(len(testX)),testX])
    reg=.1*np.eye(X.shape[1]);reg[0,0]=0
    W=np.linalg.solve(X.T@X+reg,X.T@Y)
    return float(np.mean((testX@W-yt)**2))
def run(repeats=12,n=64,test_n=128):
    rows=[]
    for d in DOMAINS:
        for k in range(repeats):
            base=3000000+k*10000
            candidate=data(d,range(base,base+n))
            control=data(d,range(base+2000,base+2000+n))
            repeat_control=control[:8]*(n//8)
            test=[make_problem(d,s) for s in range(base+6000,base+6000+test_n)]
            # Check every candidate artifact against separate oracle and final gate.
            for p,c in candidate+control:
                assert target(d,c)==oracle(d,p),(d,p,c,oracle(d,p))
                assert Validator(4,approved=[problem_key(d,p)]).evaluate(dumps(paper([c]))).status=='verified'
            poisoned=[]
            for i,(p,c) in enumerate(candidate):
                if i%4==0:
                    c=json.loads(json.dumps(c))
                    if d=='quantum':c['result']['circuit']+=['H']*12
                    elif d=='physics':c['result']['invariant']=[8,8,8]
                    elif d=='biology':c['result']['objective']+=50
                    else:c['result']['cost']+=50
                poisoned.append((p,c))
            row={'domain':d,'repeat':k}
            for name,pairs in [('candidate',candidate),('diverse_control',control),('repetitive_control',repeat_control),('poisoned_unfiltered',poisoned)]:
                row[name]=fit_eval(d,pairs,test)
            rows.append(row)
    summary=[]
    for d in DOMAINS:
        r=[x for x in rows if x['domain']==d]
        vals={n:statistics.mean(x[n] for x in r) for n in ['candidate','diverse_control','repetitive_control','poisoned_unfiltered']}
        delta=[x['diverse_control']-x['candidate'] for x in r]
        half=1.96*statistics.stdev(delta)/len(delta)**.5
        summary.append({'domain':d,**vals,'diverse_minus_candidate':statistics.mean(delta),'approx_95_interval':[statistics.mean(delta)-half,statistics.mean(delta)+half]})
    return {'repeats':repeats,'train_examples_per_fit':n,'holdout_per_repeat':test_n,'fits':len(rows)*4,'rows':rows,'summary':summary,'metric':'mean squared prediction error; lower better; scale differs by domain'}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',default='results/science-v2-uplift.json');args=ap.parse_args()
    r=run();Path(args.output).write_text(json.dumps(r,indent=2)+'\n')
    for s in r['summary']:print(s)
