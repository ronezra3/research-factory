"""Controlled null experiment: benchmark selection/leakage and multiple testing.
No true signal is present. All random classifiers have 50% expected accuracy.
"""
import json,math
from pathlib import Path
import numpy as np
def run(trials=1500,m=256,n=128):
    rng=np.random.default_rng(985070)
    # Independent dev and final test scores from the exact null distribution.
    dev=rng.binomial(n,.5,(trials,m));test=rng.binomial(n,.5,(trials,m))
    p=np.array([sum(math.comb(n,j) for j in range(k,n+1))/2**n for k in range(n+1)])
    selected=dev.argmax(axis=1)
    final=test[np.arange(trials),selected]
    leaked=test.max(axis=1)
    cases={'preregistered_one_hidden':p[final]<=.05,
           'leaked_select_best_nominal':p[leaked]<=.05,
           'all_candidates_bonferroni':p[leaked]<=.05/m,
           'leaked_select_best_effect_10pp':(p[leaked]<=.05)&(leaked/n>=.60)}
    return {'trials':trials,'candidates_each_trial':m,'hidden_examples':n,'true_effect':0,
            'false_discovery':{k:{'count':int(v.sum()),'rate':float(v.mean())} for k,v in cases.items()},
            'mean_leaked_best_accuracy':float(np.mean(leaked/n)),
            'mean_independent_selected_accuracy':float(np.mean(final/n))}
if __name__=='__main__':
    r=run();Path('results/science-selection-bias.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
