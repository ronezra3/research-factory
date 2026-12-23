"""Second adversarial pass: generalized semantic novelty and trace-aware citations."""
import itertools
from collections import Counter
from .academic import *
from .schema import parse, keys, Limits, Budget, bounded_int
from .closure import ClosureIndex
def wires(rule):
    return tuple(sorted(set(''.join(rule.left+rule.right))))
def remap(word,mapping):
    return tuple(''.join(mapping[x] for x in g) for g in word)
def family_key(rule):
    if rule.domain!='algorithms':return rule.key
    mapping=dict(zip(wires(rule),'0123'))
    return rule_key(rule.domain,remap(rule.left,mapping),remap(rule.right,mapping))
def embeddings(rule):
    if rule.domain!='algorithms':return [rule]
    old=wires(rule)
    return [Rule(rule.domain,remap(rule.left,dict(zip(old,chosen))),remap(rule.right,dict(zip(old,chosen))))
            for chosen in itertools.combinations('0123',len(old))]
class GeneralizedValidator:
    """No automatic global novelty or payment; finite family normalization."""
    def __init__(self,corpus=None,limits=Limits()):
        self.limits=limits
        self.corpus={r.id:r for r in (seed_rules() if corpus is None else corpus)}
        self.index={}
        self.families=set();self.closure={}
        for r in self.corpus.values():self._index(r)
    def _index(self,r):
        if len(r.right)>=len(r.left) or signature(r.domain,r.left)!=signature(r.domain,r.right):raise ValueError('bad_corpus')
        self.families.add(family_key(r));self.closure.pop(r.domain,None)
        for e in embeddings(r):
            self.index.setdefault(e.id,[]).append(r.id)
    def evaluate(self,raw,commit=False):
        b=Budget(self.limits.work);verified=novel=cites=False;actual=set()
        try:
            p=parse(raw,self.limits);keys(p,'version domain scope left right proof citations')
            if p['version']!=3:raise ValueError('version')
            d=p['domain'];left=valid_word(d,p['left']);right=valid_word(d,p['right'])
            if len(right)>=len(left):raise ValueError('no_compression')
            b.charge((len(left)+len(right)+1)*16)
            if signature(d,left)!=signature(d,right):raise ValueError('counterexample')
            verified=True
            if p['scope']!=SCOPES[d]:raise ValueError('scope')
            declared=p['citations'];steps=p['proof']
            if type(declared) is not list or len(declared)>16 or any(type(x) is not str for x in declared) or len(set(declared))!=len(declared):raise ValueError('citations_schema')
            if type(steps) is not list or not 1<=len(steps)<=8:raise ValueError('proof_schema')
            w=left
            for step in steps:
                keys(step,'at left right ref')
                a=valid_word(d,step['left']);z=valid_word(d,step['right'])
                pos=bounded_int(step['at'],0,len(w))
                if not a or len(z)>=len(a) or w[pos:pos+len(a)]!=a:raise ValueError('bad_step')
                b.charge((len(a)+len(z)+1)*16)
                if signature(d,a)!=signature(d,z):raise ValueError('bad_step_identity')
                possible=self.index.get(ident(d,a,z),[])
                if step['ref']:
                    if step['ref'] not in possible:raise ValueError('wrong_citation_binding')
                    actual.add(step['ref'])
                elif possible:
                    # Deterministic inferred reference; cannot infer unpublished
                    # or merely intellectual sources. The exact proof step matters.
                    actual.add(sorted(possible)[0])
                w=w[:pos]+z+w[pos+len(a):]
            if w!=right:raise ValueError('proof_end')
            if actual!=set(declared):raise ValueError('citation_mismatch')
            cites=True;r=Rule(d,left,right)
            if family_key(r) in self.families:raise ValueError('known_generalized_rule')
            novel=True
            if d not in self.closure:
                expanded={e.id:e for q in self.corpus.values() if q.domain==d for e in embeddings(q)}
                self.closure[d]=ClosureIndex(d,expanded.values())
            prior=self.closure[d].reduce(left,b)
            gain=len(prior)-len(right)
            if gain<=0:raise ValueError('derivable_from_generalized_corpus')
            if len(prior)<len(left):raise ValueError('derived_requires_marginal_ablation')
            # Detect new claims that merely add unchanged context to a subclaim.
            for i in range(len(left)):
                for j in range(i+2,len(left)+1):
                    if j-i==len(left):continue
                    pre=left[:i];post=left[j:]
                    if len(right)>=len(pre)+len(post) and right[:i]==pre and (not post or right[-len(post):]==post):
                        mid=right[i:len(right)-len(post) if post else len(right)]
                        if len(mid)<j-i and signature(d,left[i:j])==signature(d,mid):raise ValueError('context_padding')
            if commit:self.corpus[r.id]=r;self._index(r)
            return AcademicVerdict(True,True,True,True,tuple(sorted(actual)),'novel_within_generalized_corpus',gain,b.used)
        except (ValueError,TypeError,KeyError,IndexError,RecursionError) as e:
            return AcademicVerdict(verified,novel,False,cites,tuple(sorted(actual)),str(e)[:100],0,b.used)
def discover_v4(d,depth=4):
    v=GeneralizedValidator();best=shortest_words(d,depth);counts=Counter();accepted=[]
    for n in range(2,depth+1):
        for left in itertools.product(ALPHABETS[d],repeat=n):
            right=best[signature(d,left)]
            if len(right)>=len(left):continue
            p=proposal(d,left,right,v.corpus)
            if not p['proof'][0]['ref']:
                possible=v.index.get(ident(d,left,right),[])
                if possible:p['proof'][0]['ref']=sorted(possible)[0];p['citations']=[sorted(possible)[0]]
            verdict=v.evaluate(dumps(p),commit=True);counts[verdict.reason]+=1
            if verdict.eligible:accepted.append((p,verdict))
    return accepted,counts,v
def attack_study(d,records):
    """Fresh attacks specifically designed after the first validator failed."""
    out=Counter();cases=[]
    corpus=seed_rules()
    for p,orig in records:
        # First accepted independent rule is inserted into a snapshot for clone attacks.
        r=Rule(d,tuple(p['left']),tuple(p['right']))
        v3=AcademicValidator(corpus,3)
        # Prior padding: prepend a valid known rewrite, then new claim.
        hist=next(q for q in corpus if q.domain==d)
        # All comparator source lengths <= 4, known first rule lengths 2.
        l=hist.left+r.left;z=hist.right+r.right
        trace=[{'at':0,'left':list(hist.left),'right':list(hist.right),'ref':hist.id},
               {'at':len(hist.right),'left':list(r.left),'right':list(r.right),'ref':''}]
        if len(l)<=8:
            q=proposal(d,l,z,v3.corpus,trace,[hist.id]);cases.append(('historical_padding',q,list(corpus)))
        if d=='algorithms':
            for e in embeddings(r):
                if e.id!=r.id:
                    q=proposal(d,e.left,e.right,{})
                    cases.append(('relabel_clone',q,list(corpus)+[r]))
        corpus.append(r)
    for kind,q,c in cases:
        a=AcademicValidator(c,3).evaluate(dumps(q));b=GeneralizedValidator(c).evaluate(dumps(q))
        out[kind+'_n']+=1;out[kind+'_v3_admitted']+=a.eligible;out[kind+'_v4_admitted']+=b.eligible
        out[kind+'_v4_'+b.reason]+=1
    return dict(out)
if __name__=='__main__':
    import json
    from pathlib import Path
    from .academic_study import transfer
    out={}
    for d in ALPHABETS:
        records,_,_=discover(d,4)
        r,c,v=discover_v4(d,4)
        print(d,'v3',len(records),'v4',len(r),c,flush=True)
        attacks=attack_study(d,records)
        # Transfer tests use primary rule plus all licensed embeddings; no
        # reward for a separately relabeled contribution.
        e={}
        for p,verdict in r:
            for x in embeddings(Rule(d,tuple(p['left']),tuple(p['right']))):
                e[x.id]=(proposal(d,x.left,x.right,{}),verdict)
        out[d]={'rules_v3':len(records),'independent_rule_families_v4':len(r),
                'eligible_embeddings':len(e),'reasons':dict(c),'adaptive_attacks':attacks,
                'transfer':transfer(d,list(e.values()))}
        print(d,'attacks',attacks,'transfer',out[d]['transfer']['selected_vs_prior_mean'],flush=True)
    Path('results/science-academic-v4.json').write_text(json.dumps(out,indent=2)+'\n')
