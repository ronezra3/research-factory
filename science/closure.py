"""Indexed, exact decreasing-rewrite closure."""
from collections import defaultdict,deque
class ClosureIndex:
    def __init__(self,domain,corpus):
        self.index=defaultdict(set)
        self.domain=domain
        for r in corpus:
            if r.domain==domain:self.index[r.left].add(r.right)
        self.index={k:tuple(sorted(v)) for k,v in self.index.items()}
        self.lengths=tuple(sorted({len(k) for k in self.index}))
    def reduce(self,w,budget,max_states=2000):
        q=deque([w]);seen={w};best=w
        while q:
            x=q.popleft();budget.charge(1)
            if (len(x),x)<(len(best),best):best=x
            for i in range(len(x)):
                for n in self.lengths:
                    if i+n>len(x):break
                    budget.charge(1)
                    for dest in self.index.get(x[i:i+n],()):
                        budget.charge(1)
                        z=x[:i]+dest+x[i+n:]
                        if z not in seen:
                            if len(seen)>=max_states:raise ValueError('closure_budget')
                            seen.add(z);q.append(z)
        return best

