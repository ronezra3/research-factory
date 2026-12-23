"""Learn a bounded rewrite-search policy from verified scientific claims.
Fresh windows are longer than all training words; exact oracle is used only
after the model chooses its two query candidates. Controls use equal sample
counts, fit counts, feature representation and true labels (except poison).
"""
import json,itertools,random,statistics
from collections import defaultdict
from pathlib import Path
import numpy as np
from .academic import ALPHABETS,signature,seed_rules,Rule
from .academic_study import oracle_map
from .academic_v4 import discover_v4,embeddings

def feature(d,w):
    a=ALPHABETS[d];idx={g:i for i,g in enumerate(a)}
    unigram=np.zeros(len(a));bigram=np.zeros((len(a),len(a)));pos=np.zeros((6,len(a)))
    for i,g in enumerate(w):unigram[idx[g]]+=1;pos[i,idx[g]]=1
    for g,h in zip(w,w[1:]):bigram[idx[g],idx[h]]+=1
    return np.r_[1,len(w)/6,unigram/6,bigram.flatten()/5,pos.flatten()]
def train(X,y):
    a=np.eye(X.shape[1])*.35;a[0,0]=0
    return np.linalg.solve(X.T@X+a,X.T@y)
def measure(X,Y,weights):
    predictions=X@weights
    chosen=np.argsort(-predictions,axis=1,kind='stable')[:,:2]
    best=np.take_along_axis(Y,chosen,axis=1).max(axis=1)
    return float(best.mean()),float(np.mean((predictions-Y)**2)),float(np.mean(best==Y.max(axis=1)))
def run(repeats=16,episodes=200,n=96):
    results={}
    for d in ALPHABETS:
        records,counts,validator=discover_v4(d,4)
        rules={}
        for p,v in records:
            for r in embeddings(Rule(d,tuple(p['left']),tuple(p['right']))):rules[r.left]=r
        oracle=oracle_map(d)
        def label(w):return len(w)-len(oracle[signature(d,w)])
        pool=[w for k in range(2,5) for w in itertools.product(ALPHABETS[d],repeat=k)]
        lab={w:label(w) for w in pool}
        negatives=[w for w in pool if lab[w]==0]
        strata=defaultdict(list)
        for w in pool:strata[(len(w),lab[w])].append(w)
        prior=[r.left for r in seed_rules() if r.domain==d]
        candidate=list(rules)
        rows=[];overlaps=[]
        for rep in range(repeats):
            rng=random.Random(30000+rep)
            positives=rng.sample(candidate,min(n//2,len(candidate)))
            while len(positives)<n//2:positives.append(rng.choice(candidate))
            neg=rng.sample(negatives,n//2) if len(negatives)>=n//2 else rng.choices(negatives,k=n//2)
            new=positives+neg
            # Match every candidate example's length AND true gain. This is a
            # much harder control than repetitive historical examples.
            matched=[rng.choice(strata[(len(w),lab[w])]) for w in new]
            random_true=rng.sample(pool,n)
            historical=rng.choices(prior,k=n//2)+neg
            datasets={'discovery':new,'matched_true_control':matched,'random_true_control':random_true,
                      'historical_control':historical,'poisoned_discovery':new}
            overlaps.append(len(set(new)&set(matched)))
            test_rng=random.Random(9900000+rep)
            windows=[[tuple(test_rng.choices(ALPHABETS[d],k=test_rng.choice((5,6)))) for _ in range(8)] for _ in range(episodes)]
            assert all(len(w)>4 for e in windows for w in e)
            X=np.array([[feature(d,w) for w in e] for e in windows]);Y=np.array([[label(w) for w in e] for e in windows],float)
            rr={'rep':rep,'oracle_best':float(Y.max(axis=1).mean()),'random_queries':float(Y[:,:2].max(axis=1).mean())}
            for name,words in datasets.items():
                tx=np.array([feature(d,w) for w in words]);ty=np.array([lab[w] for w in words],float)
                if name=='poisoned_discovery':
                    for j in range(0,len(ty),4):ty[j]=6-ty[j]
                weights=train(tx,ty)
                saving,mse,hit=measure(X,Y,weights)
                rr[name]={'mean_saving':saving,'mse':mse,'optimal_hit_rate':hit}
            rows.append(rr)
        comparisons={}
        for name in ['matched_true_control','random_true_control','historical_control','poisoned_discovery']:
            ds=[r['discovery']['mean_saving']-r[name]['mean_saving'] for r in rows]
            m=statistics.mean(ds);h=1.96*statistics.stdev(ds)/len(ds)**.5
            comparisons[name]={'mean_extra_gates_saved':m,'approx_ci':[m-h,m+h]}
        results[d]={'discovered_rules':len(records),'train_examples':n,'test_episodes_per_repeat':episodes,'repeats':repeats,
                    'fits':repeats*5,'query_budget':2,'candidates_per_episode':8,'mean_control_example_overlap':statistics.mean(overlaps),
                    'means':{name:{k:statistics.mean(r[name][k] for r in rows) for k in ['mean_saving','mse','optimal_hit_rate']}
                             for name in datasets},'comparisons':comparisons,'all_rows':rows}
        print(d,json.dumps(results[d]['comparisons']),flush=True)
    return results
if __name__=='__main__':
    result=run();Path('results/science-academic-learning.json').write_text(json.dumps(result,indent=2)+'\n')
