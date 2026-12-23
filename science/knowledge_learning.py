"""Matched-data learned search with structured, verified scientific knowledge.
All model groups train on identical examples. Only frozen knowledge features
vary; same dimensions, fixed number of instantiated rules and two
expensive oracle queries per test episode.
"""
import json,random,statistics,itertools
from pathlib import Path
import numpy as np
from .academic import *
from .academic_learning import feature,train,measure
from .academic_study import optimizer,oracle_map,choose_rules
from .academic_v4 import discover_v4,embeddings

def run(repeats=12,episodes=160,n=96,seed_offset=0):
    results={}
    for d in ALPHABETS:
        records,_,_=discover_v4(d,4);allr={}
        for p,v in records:
            for r in embeddings(Rule(d,tuple(p['left']),tuple(p['right']))):allr[r.id]=r
        rec=[(proposal(d,r.left,r.right,{}),None) for r in allr.values()]
        rng=random.Random(7358);dev=[tuple(rng.choices(ALPHABETS[d],k=rng.randint(8,18))) for _ in range(48)]
        picked=choose_rules(d,rec,dev,12)
        base=seed_rules();oracle=oracle_map(d)
        train_pool=[w for k in range(2,5) for w in itertools.product(ALPHABETS[d],repeat=k)]
        def label(w):return len(w)-len(oracle[signature(d,w)])
        def features(w,rs):
            # These are computable knowledge-derived features; no oracle labels.
            x,u=optimizer(d,w,rs)
            return np.r_[feature(d,w),(len(w)-len(x))/6, sum(u.values())/6]
        rows=[]
        for rep in range(repeats):
            rng=random.Random(50100+rep+seed_offset)
            words=rng.sample(train_pool,n)
            y=np.array([label(w) for w in words],float)
            random_rules=rng.sample(list(allr.values()),len(picked))
            test_rng=random.Random(19900000+rep+seed_offset)
            test=[[tuple(test_rng.choices(ALPHABETS[d],k=test_rng.choice((5,6)))) for _ in range(8)] for _ in range(episodes)]
            ytest=np.array([[label(w) for w in e] for e in test],float)
            configs={'historical':base,'random_verified':base+random_rules,'optimized_verified':base+picked}
            row={'rep':rep,'oracle_best':float(ytest.max(axis=1).mean())}
            for name,rules in configs.items():
                tx=np.array([features(w,rules) for w in words])
                # Cache independent repeated local windows per group, no cross group labels.
                cache={}
                def f(w):
                    if w not in cache:cache[w]=features(w,rules)
                    return cache[w]
                x=np.array([[f(w) for w in e] for e in test]);weights=train(tx,y)
                saving,mse,hit=measure(x,ytest,weights)
                row[name]={'mean_saving':saving,'mse':mse,'optimal_hit_rate':hit}
            rows.append(row)
        comparisons={}
        for control in ('historical','random_verified'):
            delta=[r['optimized_verified']['mean_saving']-r[control]['mean_saving'] for r in rows]
            m=statistics.mean(delta);h=1.96*statistics.stdev(delta)/len(delta)**.5
            comparisons[control]={'mean_extra_gates_saved':m,'approx_ci':[m-h,m+h]}
        results[d]={'seed_offset':seed_offset,'repeats':repeats,'episodes_per_repeat':episodes,'same_training_examples_each_fit':n,
            'fits':len(rows)*3,'candidate_windows':8,'oracle_query_budget':2,'added_rule_budget':len(picked),
            'means':{name:{k:statistics.mean(r[name][k] for r in rows) for k in ('mean_saving','mse','optimal_hit_rate')}
                     for name in configs},'comparisons':comparisons,'all_rows':rows}
        print(d,json.dumps(results[d]['comparisons']),flush=True)
    return results
if __name__=='__main__':
    r=run();Path('results/science-knowledge-learning.json').write_text(json.dumps(r,indent=2)+'\n')
