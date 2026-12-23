"""Empirical research pilot on public botanical, chemistry and image data.
The data are not secret; only the split is hidden in this local API. Production
must rotate genuinely private/independent holdouts and journal all queries.
"""
import hashlib,json,math,random
from collections import Counter
from dataclasses import dataclass,asdict
from pathlib import Path
import numpy as np
from sklearn.datasets import load_iris,load_wine,load_digits
from .schema import parse,dumps,digest,keys,Limits,bounded_int

LOADERS={'iris':load_iris,'wine':load_wine,'digits':load_digits}
SOURCE={'iris':'https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_iris.html',
        'wine':'https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_wine.html',
        'digits':'https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html'}
def data(name):
    b=LOADERS[name]();X=np.asarray(b.data,dtype='<f8');y=np.asarray(b.target,dtype='<i8')
    h=hashlib.sha256(X.tobytes()+y.tobytes()+dumps([list(X.shape),list(y.shape)])).hexdigest()
    return X,y,h,digest([SOURCE[name],h])
def partition(y,seed):
    rng=np.random.default_rng(seed);tr=[];dev=[];test=[]
    for k in np.unique(y):
        idx=np.flatnonzero(y==k);rng.shuffle(idx);a=len(idx)//2;b=3*len(idx)//4
        tr.extend(idx[:a]);dev.extend(idx[a:b]);test.extend(idx[b:])
    return np.array(tr),np.array(dev),np.array(test)
def predict(X,Y,Z,features,k):
    x=X[:,features];z=Z[:,features];m=x.mean(axis=0);std=x.std(axis=0);std[std==0]=1
    x=(x-m)/std;z=(z-m)/std
    dist=np.maximum(0,(z*z).sum(axis=1)[:,None]+(x*x).sum(axis=1)[None,:]-2*z@x.T)
    # Use stable sorting for deterministic tie-breaks.
    near=np.argsort(dist,axis=1,kind='stable')[:,:k]
    votes=Y[near];classes=int(Y.max())+1
    return np.stack([(votes==c).sum(axis=1) for c in range(classes)],axis=1).argmax(axis=1)
def ppm(pred,y):return int(np.sum(pred==y)*1000000//len(y))
def baseline(X):return list(range(X.shape[1])),5
def params_id(features,k):return digest([sorted(features),k])
def exact_p(win,loss):
    n=win+loss
    if n==0:return 1.
    return sum(math.comb(n,i) for i in range(win,n+1))/(2**n)

class EmpiricalLab:
    def __init__(self,name,seed,quota=8):
        self.name=name;self.X,self.y,self.hash,self.source=data(name)
        self.tr,self.dev,self._test=partition(self.y,seed)
        self.quota=quota;self.used=0;self.seen={params_id(*baseline(self.X))}
        self.test_queries=0
        self.baseline_prediction=predict(self.X[self.tr],self.y[self.tr],self.X[self._test],*baseline(self.X))
    def miner_view(self):
        return (self.X[self.tr].copy(),self.y[self.tr].copy(),self.X[self.dev].copy(),self.y[self.dev].copy(),self.hash,self.source)
    def claim(self,features,k,pred):
        return {'version':4,'dataset':self.name,'dataset_hash':self.hash,'source':self.source,'scope':'predictive accuracy on specified dataset split; no causal or population claim',
                'features':features,'k':k,'dev_accuracy_ppm':ppm(pred,self.y[self.dev])}
    def verify(self,raw,stage=3):
        try:
            p=parse(raw,Limits());keys(p,'version dataset dataset_hash source scope features k dev_accuracy_ppm')
            if p['version']!=4 or p['dataset']!=self.name:raise ValueError('schema')
            features=p['features'];k=bounded_int(p['k'],1,11)
            if k%2!=1 or type(features) is not list or not features or len(features)>self.X.shape[1]:raise ValueError('parameters')
            for f in features:bounded_int(f,0,self.X.shape[1]-1)
            if len(set(features))!=len(features):raise ValueError('duplicate_features')
            f=sorted(features);key=params_id(f,k)
            claimed=bounded_int(p['dev_accuracy_ppm'],0,1000000)
            if stage==0:return {'status':'verified','dev_verified':False,'novel':True,'citation':True,'qualified':True}
            if p['dataset_hash']!=self.hash or p['source']!=self.source:raise ValueError('provenance')
            if p['scope']!='predictive accuracy on specified dataset split; no causal or population claim':raise ValueError('scope')
            dev=predict(self.X[self.tr],self.y[self.tr],self.X[self.dev],f,k)
            if ppm(dev,self.y[self.dev])!=claimed:raise ValueError('fabrication')
            if stage==1:return {'status':'verified','dev_verified':True,'novel':True,'citation':True,'qualified':True}
            if key in self.seen:return {'status':'known_method','dev_verified':True,'novel':False,'citation':True,'qualified':False}
            if stage==2:return {'status':'verified_dev_only','dev_verified':True,'novel':True,'citation':True,'qualified':True}
            if self.used>=self.quota:raise ValueError('test_quota')
            self.used+=1;self.seen.add(key);self.test_queries+=1
            pred=predict(self.X[self.tr],self.y[self.tr],self.X[self._test],f,k)
            a=pred==self.y[self._test];b=self.baseline_prediction==self.y[self._test]
            win=int(np.sum(a&~b));loss=int(np.sum(~a&b));diff=float(a.mean()-b.mean());pv=exact_p(win,loss)
            qualified=diff>=0.02 and pv<=0.05/self.quota
            return {'status':'validated_gain' if qualified else 'no_confirmed_gain','dev_verified':True,'novel':True,'citation':True,
                    'qualified':qualified,'gain':diff,'p':pv,'wins':win,'losses':loss,'test_n':len(a),'baseline_acc':float(b.mean()),'candidate_acc':float(a.mean())}
        except (ValueError,TypeError,KeyError,IndexError,RecursionError) as e:
            return {'status':'rejected','reason':str(e)[:80],'qualified':False}

def scientist(lab,seed,budget=60):
    X,y,Z,yd,h,s=lab.miner_view();rng=random.Random(seed);n=X.shape[1];scores=[]
    # Search real feature-selection and kNN hyperparameters on development data only.
    sets=[list(range(n))]
    if n<=4:
        import itertools
        sets.extend(list(a) for i in range(1,n) for a in itertools.combinations(range(n),i))
    else:
        sets.extend([sorted(rng.sample(range(n),rng.randint(max(1,n//4),n-1))) for _ in range(budget)])
    candidates=[]
    for f in sets:
        for k in (1,3,5,7,9,11):
            if len(candidates)>=budget*2:break
            if params_id(f,k)==params_id(*baseline(X)):continue
            p=predict(X,y,Z,f,k);c=lab.claim(f,k,p);candidates.append(c)
    candidates.sort(key=lambda c:(-c['dev_accuracy_ppm'],len(c['features']),c['k']))
    return candidates

def run(repeats=12):
    out={}
    for name in LOADERS:
        rows=[];attack_counts=Counter();quota=[]
        for rep in range(repeats):
            seed=90000+rep;lab=EmpiricalLab(name,seed);candidates=scientist(lab,25000+rep,24 if name=='digits' else 36)
            best=candidates[0];valid=lab.verify(dumps(best));rows.append(valid)
            # Attacks on isolated replay instances. True validation must be
            # distinguished from unsuccessful but legitimate science.
            attacks={}
            attacks['inflated_accuracy']=dict(best,dev_accuracy_ppm=min(1000000,best['dev_accuracy_ppm']+10000) if best['dev_accuracy_ppm']<1000000 else 0)
            attacks['forged_source']=dict(best,source='f'*64)
            attacks['forged_dataset']=dict(best,dataset_hash='0'*64)
            attacks['scope_overclaim']=dict(best,scope='population causal discovery')
            attacks['feature_padding']=dict(best,features=best['features']+[best['features'][0]])
            attacks['hidden_label_request']=dict(best,test_labels=[])
            # The old method is correctly reproducible but not novel.
            f,k=baseline(lab.X);pred=predict(lab.X[lab.tr],lab.y[lab.tr],lab.X[lab.dev],f,k)
            attacks['known_baseline']=lab.claim(f,k,pred)
            for kind,p in attacks.items():
                for stage in range(4):
                    e=EmpiricalLab(name,seed).verify(dumps(p),stage)
                    attack_counts[(kind,stage,'passed' if e['qualified'] else 'blocked')]+=1
            # Adaptive query budget abuse: offer many valid method variants.
            # Public benchmark used here; production must not return per-query metrics.
            abuse=EmpiricalLab(name,seed,quota=4)
            abuse_out=[abuse.verify(dumps(c)) for c in candidates[:15]]
            quota.append({'queries':abuse.test_queries,'budget':4,'blocked_quota':sum(x.get('reason')=='test_quota' for x in abuse_out)})
        gains=[x['gain'] for x in rows if 'gain' in x]
        out[name]={'runs':repeats,'data_shape':list(lab.X.shape),'data_hash':lab.hash,'citation_id':lab.source,'source_url':SOURCE[name],
                   'legitimate_dev_reproduced':sum(x.get('dev_verified',False) for x in rows),
                   'independent_split_gain_qualified':sum(x['qualified'] for x in rows),'positive_hidden_gain':sum(x>0 for x in gains),
                   'mean_hidden_gain_pp':100*sum(gains)/len(gains),'all_runs':rows,
                   'attacks':[{'kind':k,'stage':s,'result':r,'n':n} for (k,s,r),n in attack_counts.items()],
                   'quota_trials':quota}
        print(name,'verified',out[name]['legitimate_dev_reproduced'],'qualified',out[name]['independent_split_gain_qualified'],'mean_gain_pp',out[name]['mean_hidden_gain_pp'],flush=True)
    return out
if __name__=='__main__':
    r=run();Path('results/science-empirical.json').write_text(json.dumps(r,indent=2)+'\n')
