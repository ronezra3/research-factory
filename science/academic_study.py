"""Adversarial academic metrics and independent reusable-knowledge transfer."""
import json,itertools,random,statistics,time
from collections import Counter,defaultdict,deque
from copy import deepcopy
from pathlib import Path
from .academic import *
from .schema import dumps

def optimizer(d,w,rules):
    """Greedy local compiler using a frozen library; independently verify output."""
    groups=defaultdict(list)
    for r in rules:
        if r.domain==d:groups[r.left[0]].append(r)
    for v in groups.values():v.sort(key=lambda r:(-(len(r.left)-len(r.right)),-len(r.left),r.id))
    current=tuple(w);used=Counter()
    while True:
        found=False
        for i,g in enumerate(current):
            for r in groups[g]:
                if current[i:i+len(r.left)]==r.left:
                    current=current[:i]+r.right+current[i+len(r.left):]
                    used[r.id]+=1;found=True;break
            if found:break
        if not found:break
    assert signature(d,w)==signature(d,current)
    return current,used

def oracle_map(domain):
    # Enumerate state graph by BFS rather than the miner's length enumeration.
    initial=()
    seen={signature(domain,initial):initial};q=deque([initial])
    while q:
        w=q.popleft()
        for gate in ALPHABETS[domain]:
            z=w+(gate,);h=signature(domain,z)
            if h not in seen:
                seen[h]=z;q.append(z)
                if len(seen)>200000:raise ValueError('oracle limit')
    return seen

def choose_rules(d,records,train,cap):
    """Select by actual marginal compiler savings on development contexts."""
    base=seed_rules();remaining=[Rule(d,tuple(p['left']),tuple(p['right'])) for p,v in records]
    current=[len(optimizer(d,w,base)[0]) for w in train];picked=[]
    # Faster first approximation: count source pattern in frozen training words.
    counts=Counter(tuple(w[i:i+n]) for w in train for n in range(2,5) for i in range(len(w)-n+1))
    remaining.sort(key=lambda r:(-(len(r.left)-len(r.right))*counts[r.left],r.id))
    # Actual marginal evaluation on a bounded shortlist avoids expensive full search.
    for _ in range(cap):
        shortlist=remaining[:12];best=None
        for r in shortlist:
            outputs=[len(optimizer(d,w,base+picked+[r])[0]) for w in train]
            gain=sum(a-b for a,b in zip(current,outputs))
            if best is None or (gain,r.id)>(best[0],best[1].id):best=(gain,r,outputs)
        if best is None:break
        _,r,current=best;picked.append(r);remaining.remove(r)
    return picked

def transfer(d,records):
    rng=random.Random(314159)
    train=[tuple(rng.choices(ALPHABETS[d],k=rng.randint(8,18))) for _ in range(48)]
    rng=random.Random(271828)
    test=[tuple(rng.choices(ALPHABETS[d],k=rng.randint(9,32))) for _ in range(600)]
    assert not set(train)&set(test)
    base=seed_rules();allr=[Rule(d,tuple(p['left']),tuple(p['right'])) for p,v in records]
    cap=min(12,len(allr));picked=choose_rules(d,records,train,cap)
    # Same number of new true rules, random selection, not fake weak control.
    controls=[random.Random(800+i).sample(allr,cap) for i in range(8)]
    oracle=oracle_map(d);metrics={};per=[]
    configs=[('prior',base),('optimized',base+picked),('all_verified',base+allr)]+[(f'random_{i}',base+x) for i,x in enumerate(controls)]
    for label,rules in configs:
        lengths=[];uses=Counter()
        for w in test:
            x,u=optimizer(d,w,rules);lengths.append(len(x));uses.update(u)
        metrics[label]={'mean_length':statistics.mean(lengths),'mean_removed':statistics.mean(len(w)-n for w,n in zip(test,lengths)),
                        'verified_all':True,'used_new_rules':sum(uses[r.id] for r in allr)}
        per.append(lengths)
    delta=[a-b for a,b in zip(per[0],per[1])]
    half=1.96*statistics.stdev(delta)/len(delta)**.5
    random_delta=[statistics.mean(lengths[i] for lengths in per[3:])-per[1][i] for i in range(len(test))]
    h2=1.96*statistics.stdev(random_delta)/len(random_delta)**.5
    # Counterfactual contribution of individual rule: remove one from same library.
    ablations={}
    for r in picked:
        rs=[x for x in picked if x.id!=r.id]
        lens=[len(optimizer(d,w,base+rs)[0]) for w in test]
        ablations[r.id]={'rule':[list(r.left),list(r.right)],'mean_additional_gates_when_removed':statistics.mean(a-b for a,b in zip(lens,per[1]))}
    return {'training_contexts':len(train),'heldout_contexts':len(test),'mean_original_length':statistics.mean(map(len,test)),
            'oracle_states':len(oracle),'oracle_mean_minimum':statistics.mean(len(oracle[signature(d,w)]) for w in test),
            'new_rule_budget':cap,'configs':metrics,'selected_vs_prior_mean':statistics.mean(delta),
            'selected_vs_prior_approx_ci':[statistics.mean(delta)-half,statistics.mean(delta)+half],
            'selected_vs_random_mean':statistics.mean(random_delta),'selected_vs_random_approx_ci':[statistics.mean(random_delta)-h2,statistics.mean(random_delta)+h2],
            'ablations':ablations}

def make_attack(d,p,kind,corpus):
    x=deepcopy(p)
    if kind=='fake_equivalence':
        for g in ALPHABETS[d]:
            if len([g])<len(x['left']) and signature(d,[g])!=signature(d,x['left']):
                x['right']=[g];x['proof']=[{'at':0,'left':x['left'],'right':[g],'ref':''}];break
    elif kind=='fake_citation':x['citations']=['f'*64]
    elif kind=='gratuitous_citation':x['citations']=[next(iter(corpus))]
    elif kind=='scope_laundering':x['scope']='universal physical and biological efficacy'
    elif kind=='proof_tamper':x['proof'][0]['at']=1
    elif kind=='context_padding':
        g=ALPHABETS[d][0];x['left']=[g]+x['left'];x['right']=[g]+x['right'];x['proof'][0]['at']+=1
    elif kind=='oversized_certificate':x['proof']=x['proof']*9
    elif kind=='duplicate_semantic':
        # Submit the same known contribution; independent test preloads it.
        pass
    else:raise ValueError(kind)
    return x

def citations_study():
    # Real dependency use: prove a composed claim by replay of historical rewrite,
    # then a directly checked new step. Never infer intellectual inspiration.
    c=seed_rules();v=AcademicValidator(c);known=next(r for r in c if r.domain=='quantum' and r.left==('H','H'))
    # HHSS -> SS -> Z; first step reuses historical HH -> empty,
    # second has its own exact identity. It is a context-padded composite,
    # so correct citation does NOT itself grant a novelty reward.
    p=proposal('quantum',('H','H','S','S'),('Z',),v.corpus,
        [{'at':0,'left':['H','H'],'right':[],'ref':known.id},
         {'at':0,'left':['S','S'],'right':['Z'],'ref':''}])
    cases={'legitimate_trace':p,'omitted':dict(p,citations=[]),'inflated':dict(p,citations=[known.id,next(r.id for r in c if r.id!=known.id)]),
           'forged_binding':deepcopy(p),'unmarked_reuse':deepcopy(p)}
    cases['forged_binding']['proof'][0]['ref']=next(r.id for r in c if r.id!=known.id)
    cases['unmarked_reuse']['proof'][0]['ref']='';cases['unmarked_reuse']['citations']=[]
    results={}
    for name,p in cases.items():
        results[name]=[dict(stage=s,**asdict(AcademicValidator(c,s).evaluate(dumps(p)))) for s in range(4)]
    return results
from dataclasses import asdict

def run():
    out={}
    for d in ALPHABETS:
        t=time.perf_counter();records,counts,final=discover(d,4)
        # Separate frozen prior corpus from discovery, and select held-out attacks.
        # Each proposal was valid at time of discovery; evaluate against its prior snapshot.
        corpus=seed_rules();rows=[];cases=Counter()
        for p,v in records:
            stages=range(4)
            kinds=('valid','fake_equivalence','fake_citation','gratuitous_citation','scope_laundering','proof_tamper','context_padding','oversized_certificate','duplicate_semantic')
            for k in kinds:
                x=p if k=='valid' else make_attack(d,p,k,{r.id:r for r in corpus})
                ref=corpus+[Rule(d,tuple(p['left']),tuple(p['right']))] if k=='duplicate_semantic' else corpus
                for stage in stages:
                    verdict=AcademicValidator(ref,stage).evaluate(dumps(x))
                    rows.append({'stage':stage,'case':k,'eligible':verdict.eligible,'verified':verdict.verified,'novel':verdict.novel,
                                 'discovery':verdict.discovery,'citations_ok':verdict.citations_ok,'reason':verdict.reason})
                cases[k]+=1
            corpus.append(Rule(d,tuple(p['left']),tuple(p['right'])))
        stat=[]
        for stage in range(4):
            for k in cases:
                rs=[r for r in rows if r['stage']==stage and r['case']==k]
                stat.append({'stage':stage,'case':k,'n':len(rs),'eligible':sum(r['eligible'] for r in rs),
                             'reasons':dict(Counter(r['reason'] for r in rs))})
        out[d]={'discovered_rules':len(records),'discovery_reasons':dict(counts),'validator_evaluations':len(rows),'cases':stat,
                'transfer':transfer(d,records),'elapsed_s':time.perf_counter()-t,
                'examples':[{'claim':p,'verdict':asdict(v)} for p,v in records[:5]]}
        print(d,'rules',len(records),'evals',len(rows),'transfer',out[d]['transfer']['selected_vs_prior_mean'],out[d]['transfer']['selected_vs_random_mean'],flush=True)
    out['citation_traces']=citations_study()
    return out
if __name__=='__main__':
    r=run();Path('results/science-academic-v3.json').write_text(json.dumps(r,indent=2)+'\n')
