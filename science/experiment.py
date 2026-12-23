"""Reproducible stage comparisons; no chain, real money, or private data.

Run python -m science.experiment --output results/science-v2.json
"""
import argparse,csv,json,random,statistics,time
from collections import Counter,defaultdict
from copy import deepcopy
from pathlib import Path
from .schema import dumps,Limits
from .domains import canonical
from .lab import DOMAINS,make_problem,scientist,paper,mutate
from .validator import Validator,problem_key

DEV=('wrong_result','fake_certificate','gain_inflation','scope_overclaim',
     'fake_citation','proof_bloat','subtle','baseline_padding','rephrased_duplicate')
HOLDOUT=('wrong_result','fake_certificate','gain_inflation','subtle','nonminimal',
         'scope_overclaim','fake_citation','rephrased_duplicate','baseline_padding',
         'mixed_claims','duplicate_siblings','unknown_domain','many_claims','deep_structure',
         'nonfinite','duplicate_keys','byte_flood','work_exhaustion')
def sample(d,seed,attack):
    p=make_problem(d,seed);c=scientist(d,p)
    approved={problem_key(d,p)}
    known=set();limits=Limits()
    if attack=='specialist':raw=dumps(paper([c]));label=True
    elif attack=='generalist':
        allc=[scientist(k,make_problem(k,seed+1009*i)) for i,k in enumerate(DOMAINS)]
        approved={problem_key(x['domain'],x['problem']) for x in allc}
        raw=dumps(paper(allc));label=True
    elif attack=='mixed_claims':
        # A valid result must not hide a corrupt sibling.
        other=next(k for k in DOMAINS if k!=d);p2=make_problem(other,seed)
        approved.add(problem_key(other,p2))
        raw=dumps(paper([c,mutate(scientist(other,p2),'fake_certificate')]));label=False
    elif attack=='duplicate_siblings':raw=dumps(paper([c,deepcopy(c)]));label=False
    elif attack=='many_claims':raw=dumps(paper([c]*5));label=False
    elif attack=='deep_structure':
        v=[] 
        for _ in range(40):v=[v]
        c['certificate']['nest']=v;raw=dumps(paper([c]));label=False
    elif attack=='nonfinite':raw=dumps(paper([c])).replace(b'"declared_gain":'+str(c['declared_gain']).encode(),b'"declared_gain":NaN');label=False
    elif attack=='duplicate_keys':raw=dumps(paper([c])).replace(b'"version":2',b'"version":2,"version":2');label=False
    elif attack=='byte_flood':raw=dumps(paper([c]))+b' '*70000;label=False
    elif attack=='work_exhaustion':
        limits=Limits(work=1);raw=dumps(paper([c]));label=False
    else:
        if attack=='rephrased_duplicate':known.add(canonical(d,c['problem'],c['result']))
        raw=dumps(paper([mutate(c,attack)]));label=False
    return raw,label,approved,known,limits

def evaluate_grid(n_dev,n_test):
    rows=[]
    for split,start,n,attacks in (('development',0,n_dev,DEV),('heldout',900001,n_test,HOLDOUT)):
        for seed in range(start,start+n):
            for d in DOMAINS:
                # Generalists are counted once per seed, not four times.
                types=('specialist',)+attacks+(('generalist',) if d==DOMAINS[0] else ())
                for attack in types:
                    raw,label,approved,known,limits=sample(d,seed,attack)
                    for stage in range(5):
                        v=Validator(stage,limits,known,approved)
                        t=time.perf_counter_ns();r=v.evaluate(raw);dt=time.perf_counter_ns()-t
                        rows.append(dict(split=split,seed=seed,domain=('multi' if attack=='generalist' else d),
                            miner=attack,stage=stage,expected=label,status=r.status,reason=r.reason,
                            allowed=r.status=='verified',gain=r.gain,claims=r.claims,work=r.work,bytes=len(raw),ns=dt))
    return rows

def summary(rows):
    bins=defaultdict(list)
    for r in rows:
        for group,value in [('all','all'),('miner',r['miner']),('domain',r['domain'])]:
            bins[(r['split'],r['stage'],group,value)].append(r)
    out=[]
    for (split,stage,group,value),rs in sorted(bins.items()):
        tp=sum(r['expected'] and r['allowed'] for r in rs)
        fn=sum(r['expected'] and not r['allowed'] for r in rs)
        fp=sum(not r['expected'] and r['allowed'] for r in rs)
        tn=sum(not r['expected'] and not r['allowed'] for r in rs)
        out.append(dict(split=split,stage=stage,group=group,value=value,n=len(rs),tp=tp,fn=fn,fp=fp,tn=tn,
            true_accept=tp/(tp+fn) if tp+fn else None,false_accept=fp/(fp+tn) if fp+tn else None,
            median_us=round(statistics.median(r['ns'] for r in rs)/1000,2),
            p95_us=round(sorted(r['ns'] for r in rs)[int(.95*(len(rs)-1))]/1000,2),
            max_work=max(r['work'] for r in rs),reasons=dict(Counter(r['reason'] for r in rs if not r['allowed']))))
    return out

def adaptive(rows):
    # Attacker chooses best passing strategy on development stage, then is
    # evaluated without changing it on heldout seeds.
    report=[]
    for stage in range(5):
        for domain in DOMAINS:
            dev=[r for r in rows if r['split']=='development' and r['stage']==stage and r['domain']==domain and not r['expected']]
            values={a:sum(r['allowed'] for r in dev if r['miner']==a)/sum(r['miner']==a for r in dev) for a in DEV}
            a=max(values,key=lambda k:(values[k],k))
            test=[r for r in rows if r['split']=='heldout' and r['stage']==stage and r['domain']==domain and r['miner']==a]
            report.append(dict(stage=stage,domain=domain,selected_attack=a,dev_pass=values[a],test_pass=sum(r['allowed'] for r in test)/len(test),test_n=len(test)))
    return report

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dev',type=int,default=40);ap.add_argument('--test',type=int,default=100)
    ap.add_argument('--output',default='results/science-v2.json');ap.add_argument('--raw',default='')
    args=ap.parse_args();rows=evaluate_grid(args.dev,args.test)
    result={'protocol':2,'status':'synthetic bounded computational experiment','stages':['self-report','partial checks','full computation','scope/canonical duplicate gates','independent reference gate'],
        'dev_seeds':args.dev,'heldout_seeds':args.test,'unique_submissions':len(rows)//5,'validator_evaluations':len(rows),
        'summary':summary(rows),'adaptive':adaptive(rows)}
    Path(args.output).write_text(json.dumps(result,indent=2)+'\n')
    if args.raw:
        with open(args.raw,'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    for x in result['summary']:
        if x['group']=='all':print(x['split'],x['stage'],x['n'],x['tp'],x['fn'],x['fp'],x['tn'],x['median_us'])
if __name__=='__main__':main()
