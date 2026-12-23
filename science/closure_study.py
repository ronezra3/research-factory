"""Optimization of validator's critical novelty-closure operation.
Check result against the naive exhaustive closure before claiming speedup.
"""
import random,time,statistics,json
from dataclasses import asdict
from collections import defaultdict,deque
from pathlib import Path
from .academic import *
from .academic_v4 import discover_v4,embeddings
from .schema import Budget
from .closure import ClosureIndex

def run(n=240):
    report={}
    for d in ALPHABETS:
        records,_,v=discover_v4(d,4)
        rs={e.id:e for r in v.corpus.values() for e in embeddings(r) if e.domain==d}
        index=ClosureIndex(d,rs.values())
        rng=random.Random(242424);cases=[tuple(rng.choices(ALPHABETS[d],k=rng.randint(4,8))) for _ in range(n)]
        rows=[]
        for w in cases:
            old=Budget(2000000);new=Budget(2000000)
            t=time.perf_counter_ns();a=find_shorter(d,w,rs.values(),old);t1=time.perf_counter_ns()
            b=index.reduce(w,new);t2=time.perf_counter_ns()
            assert len(a)==len(b) and signature(d,b)==signature(d,w)
            rows.append({'old_ns':t1-t,'new_ns':t2-t1,'old_work':old.used,'new_work':new.used})
        # Budgeted stress: determine under same capped work budget how many
        # legitimate cases can be verified, not reject everything by default.
        budget_results={}
        for cap in (30,100,300,1000):
            counts=[0,0]
            for w in cases:
                try:find_shorter(d,w,rs.values(),Budget(cap));counts[0]+=1
                except ValueError:pass
                try:index.reduce(w,Budget(cap));counts[1]+=1
                except ValueError:pass
            budget_results[str(cap)]={'old_completed':counts[0],'new_completed':counts[1]}
        report[d]={'cases':n,'indexed_rules':len(rs),'identical_optimal_length':n,
                   'old_median_us':statistics.median(r['old_ns'] for r in rows)/1000,
                   'new_median_us':statistics.median(r['new_ns'] for r in rows)/1000,
                   'old_mean_work':statistics.mean(r['old_work'] for r in rows),
                   'new_mean_work':statistics.mean(r['new_work'] for r in rows),
                   'budget_results':budget_results}
        print(d,report[d],flush=True)
    return report
if __name__=='__main__':
    r=run();Path('results/science-closure-study.json').write_text(json.dumps(r,indent=2)+'\n')
