"""Reusable claim research pilot: discovery, semantic novelty, citation lineage.

A claim is a contextual rewrite in a fully specified finite algebra. Quantum
claims use exact single-qubit Clifford actions; comparator claims use the
0-1 principle for compare-exchange networks on four wires. Neither domain
claims priority over world literature.
"""
import itertools
from collections import deque, Counter
from dataclasses import dataclass
from .domains import GATES, state
from .schema import parse, dumps, digest, keys, Limits, Budget, bounded_int

ALPHABETS={'quantum':tuple(GATES),'algorithms':('01','02','03','12','13','23')}
SCOPES={'quantum':'single-qubit Clifford, global phase ignored',
        'algorithms':'four-wire ascending compare-exchange networks'}
def signature(d,word):
    if d=='quantum':return state(word)
    if d!='algorithms':raise ValueError('unsupported')
    outputs=[]
    for bits in itertools.product((0,1),repeat=4):
        a=list(bits)
        for gate in word:
            i,j=map(int,gate)
            a[i],a[j]=min(a[i],a[j]),max(a[i],a[j])
        outputs.append(tuple(a))
    return tuple(outputs)
def valid_word(d,w,limit=8):
    if d not in ALPHABETS or type(w) is not list or len(w)>limit or any(type(g) is not str or g not in ALPHABETS[d] for g in w):
        raise ValueError('word')
    return tuple(w)
def ident(d,left,right):return digest([d,list(left),list(right)])
def rule_key(d, left, right):
    # Different right-hand spellings with equivalent result and same length
    # are one contribution for this experimental optimization objective.
    return digest([d,list(left),signature(d,right),len(right)])
@dataclass(frozen=True)
class Rule:
    domain:str
    left:tuple
    right:tuple
    @property
    def id(self):return ident(self.domain,self.left,self.right)
    @property
    def key(self):return rule_key(self.domain,self.left,self.right)

def seed_rules():
    r=[Rule('quantum',(g,g),()) for g in ('H','X','Z')]
    r.append(Rule('quantum',('S',)*4,()))
    r.extend(Rule('algorithms',(g,g),(g,)) for g in ALPHABETS['algorithms'])
    # Deliberately limited, transparent reference corpus (not the literature).
    return r

def shortest_words(d,depth=5):
    best={}
    for n in range(depth+1):
        for w in itertools.product(ALPHABETS[d],repeat=n):
            best.setdefault(signature(d,w),w)
    return best

def find_shorter(d,left,corpus,budget,max_states=2000):
    """Exact closure over strict length-decreasing known transformations."""
    q=deque([left]);seen={left};best=left
    candidates=tuple(sorted((r for r in corpus if r.domain==d),key=lambda r:r.id))
    while q:
        w=q.popleft();budget.charge(1)
        if len(w)<len(best):best=w
        for r in candidates:
            for pos in range(len(w)-len(r.left)+1):
                budget.charge(1)
                if w[pos:pos+len(r.left)]==r.left:
                    y=w[:pos]+r.right+w[pos+len(r.left):]
                    if y not in seen:
                        if len(seen)>=max_states:raise ValueError('closure_budget')
                        seen.add(y);q.append(y)
    return best

@dataclass(frozen=True)
class AcademicVerdict:
    verified:bool
    novel:bool
    discovery:bool
    citations_ok:bool
    dependencies:tuple=()
    reason:str=''
    improvement:int=0
    work:int=0
    @property
    def eligible(self):return self.verified and self.novel and self.discovery and self.citations_ok
    @property
    def payable(self):return False # Separate independent transfer, novelty review, and reward gate.

class AcademicValidator:
    def __init__(self, corpus=None, stage=3, limits=Limits()):
        if stage not in (0,1,2,3):raise ValueError('stage')
        entries=seed_rules() if corpus is None else corpus
        self.corpus={r.id:r for r in entries}
        for r in self.corpus.values():
            if len(r.right)>=len(r.left) or signature(r.domain,r.left)!=signature(r.domain,r.right):raise ValueError('bad_corpus')
        self.stage=stage;self.limits=limits
    def evaluate(self,raw,commit=False):
        b=Budget(self.limits.work);verified=novel=discovery=cites=False;actual=set()
        try:
            p=parse(raw,self.limits);keys(p,'version domain scope left right proof citations')
            if p['version']!=3:raise ValueError('version')
            d=p['domain'];left=valid_word(d,p['left']);right=valid_word(d,p['right'])
            if not left or len(right)>=len(left):raise ValueError('no_compression')
            declared=p['citations'];steps=p['proof']
            if type(declared) is not list or len(declared)>16 or any(type(x) is not str for x in declared) or len(set(declared))!=len(declared):raise ValueError('citations_schema')
            if type(steps) is not list or not 1<=len(steps)<=8:raise ValueError('proof_schema')
            r=Rule(d,left,right)
            b.charge((len(left)+len(right)+1)*16)
            # V0 simulates a weak spot check: one Pauli / one Boolean input.
            ls,rs=signature(d,left),signature(d,right)
            if (ls[0]!=rs[0] if self.stage==0 else ls!=rs):raise ValueError('counterexample')
            verified=True
            # V0/V1 demonstrate what goes wrong if metadata is trusted.
            if self.stage<=1:
                novel=r.id not in self.corpus
                discovery=True
                cites=all(x in self.corpus for x in declared)
                return AcademicVerdict(verified,novel,discovery,cites,tuple(declared),'weak',len(left)-len(right),b.used)
            if p['scope']!=SCOPES[d]:raise ValueError('scope')
            w=left
            for step in steps:
                keys(step,'at left right ref')
                a=valid_word(d,step['left']);z=valid_word(d,step['right'])
                pos=bounded_int(step['at'],0,len(w))
                if not a or len(z)>=len(a) or w[pos:pos+len(a)]!=a:raise ValueError('bad_step')
                b.charge((len(a)+len(z)+1)*16)
                known=ident(d,a,z)
                if step['ref']:
                    if step['ref']!=known or known not in self.corpus:raise ValueError('wrong_citation_binding')
                    actual.add(known)
                else:
                    if self.stage>=3 and known in self.corpus:actual.add(known)
                    if signature(d,a)!=signature(d,z):raise ValueError('bad_step_identity')
                w=w[:pos]+z+w[pos+len(a):]
            if w!=right:raise ValueError('proof_end')
            if actual!=set(declared):raise ValueError('citation_mismatch')
            cites=True
            novel=not any(r.key==x.key for x in self.corpus.values())
            if not novel:raise ValueError('known_semantic_rule')
            if self.stage==2:
                discovery=True;improvement=len(left)-len(right)
            else:
                prior=find_shorter(d,left,self.corpus.values(),b)
                improvement=len(prior)-len(right)
                discovery=improvement>0
                if not discovery:raise ValueError('derivable_from_corpus')
                # Exclude nonminimal discoveries that merely pad or wrap a
                # shorter new pattern; use exact closure, not length heuristic.
                for i in range(len(left)):
                    for j in range(i+2,len(left)+1):
                        sub=left[i:j]
                        if len(sub)==len(left):continue
                        # If target is a contextual lift of a shorter identity,
                        # publish the minimal subclaim instead.
                        pre=left[:i];post=left[j:]
                        if len(right)>=len(pre)+len(post) and right[:i]==pre and (not post or right[-len(post):]==post):
                            end=len(right)-len(post) if post else len(right)
                            mid=right[i:end]
                            if len(mid)<len(sub) and signature(d,sub)==signature(d,mid):
                                raise ValueError('context_padding')
            if commit:self.corpus[r.id]=r
            return AcademicVerdict(True,True,True,True,tuple(sorted(actual)),'verified_relative_to_corpus',improvement,b.used)
        except (ValueError,TypeError,KeyError,IndexError,RecursionError) as e:
            return AcademicVerdict(verified,novel,False,cites,tuple(sorted(actual)),str(e)[:100],0,b.used)
def proposal(d,left,right,corpus,proof=None,citations=None):
    if proof is None:
        rid=ident(d,left,right)
        proof=[{'at':0,'left':list(left),'right':list(right),'ref':rid if rid in corpus else ''}]
    if citations is None:citations=sorted({s['ref'] for s in proof if s['ref']})
    return {'version':3,'domain':d,'scope':SCOPES[d],'left':list(left),'right':list(right),'proof':proof,'citations':citations}
def discover(d,depth=5):
    """Enumerate new reusable claims, not randomized instance answers."""
    best=shortest_words(d,depth)
    v=AcademicValidator(stage=3);accepted=[];counts=Counter()
    for n in range(2,depth+1):
        for left in itertools.product(ALPHABETS[d],repeat=n):
            right=best[signature(d,left)]
            if len(right)>=len(left):continue
            p=proposal(d,left,right,v.corpus)
            verdict=v.evaluate(dumps(p),commit=True);counts[verdict.reason]+=1
            if verdict.eligible:accepted.append((p,verdict))
    return accepted,counts,v
