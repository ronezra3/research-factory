"""Independent implementations to test correlated checker failure risks.
Exact projective 2x2 Gaussian integer matrices vs signed Pauli permutations;
four-wire compare-exchange truth table vs exhaustive rank assignments.
"""
import itertools,random,json,time
from pathlib import Path
from .academic import ALPHABETS,signature
# (real, imaginary) integer pairs, omit normalization of H (projective)
Z=(0,0);O=(1,0);N=(-1,0);J=(0,1)
M={'H':((O,O),(O,N)),'S':((O,Z),(Z,J)),'X':((Z,O),(O,Z)),'Z':((O,Z),(Z,N))}
def add(a,b):return a[0]+b[0],a[1]+b[1]
def mul(a,b):return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]
def matmul(a,b):return tuple(tuple(add(mul(a[i][0],b[0][j]),mul(a[i][1],b[1][j])) for j in range(2)) for i in range(2))
def matrix(w):
    a=((O,Z),(Z,O))
    for g in w:a=matmul(M[g],a)
    return tuple(v for row in a for v in row)
def qeq(a,b):
    x=matrix(a);y=matrix(b);i=next(i for i,v in enumerate(x) if v!=Z)
    return y[i]!=Z and all(mul(x[j],y[i])==mul(y[j],x[i]) for j in range(4))
# Independent compare-exchange implementation over all 256 rank patterns.
def alg_output(w):
    result=[]
    for tup in itertools.product(range(4),repeat=4):
        a=list(tup)
        for g in w:
            i=int(g[0]);j=int(g[1])
            if a[i]>a[j]:a[i],a[j]=a[j],a[i]
        result.append(tuple(a))
    return tuple(result)
def run(n=2500):
    rows={}
    for d in ALPHABETS:
        rng=random.Random(52083);mismatch=0;true=0;false=0;start=time.perf_counter()
        for i in range(n):
            a=tuple(rng.choices(ALPHABETS[d],k=rng.randint(1,7)))
            if i%2==0:
                if d=='quantum':
                    g=rng.choice(('H','X','Z'));at=rng.randrange(len(a)+1);b=a[:at]+(g,g)+a[at:]
                else:
                    at=rng.randrange(len(a));b=a[:at]+(a[at],)+a[at:]
            else:
                b=tuple(rng.choices(ALPHABETS[d],k=rng.randint(0,8)))
            x=signature(d,a)==signature(d,b)
            y=qeq(a,b) if d=='quantum' else alg_output(a)==alg_output(b)
            mismatch+=x!=y;true+=y;false+=not y
        rows[d]={'pairs':n,'independent_true':true,'independent_false':false,'disagreements':mismatch,'seconds':time.perf_counter()-start}
        print(d,rows[d],flush=True)
    return rows
if __name__=='__main__':
    r=run();Path('results/science-differential.json').write_text(json.dumps(r,indent=2)+'\n')
