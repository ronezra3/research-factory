"""Versioned validator designs and a fail-closed local science gate."""
from dataclasses import dataclass
from .schema import parse, keys, bounded_int, Limits, Budget, digest
from .domains import REGISTRY, canonical

@dataclass(frozen=True)
class Evaluation:
    status: str
    reason: str
    gain: int=0
    claims: int=0
    work: int=0
    @property
    def payable(self):
        # Local proof != originality, and model uplift is not measured here.
        return False

class Validator:
    def __init__(self, stage=3, limits=Limits(), known=(), approved=()):
        if stage not in (0,1,2,3,4):raise ValueError('stage')
        self.stage=stage;self.limits=limits;self.known=set(known);self.approved=frozenset(approved)

    def evaluate(self, raw):
        budget=Budget(self.limits.work)
        try:
            p=parse(raw,self.limits)
            keys(p,'version title claims')
            if p['version']!=2 or type(p['title']) is not str:raise ValueError('version')
            cs=p['claims']
            if type(cs) is not list or not 1<=len(cs)<=self.limits.claims:raise ValueError('claims_budget')
            pending=set(); gain=0; unsupported=False
            for c in cs:
                keys(c,'domain scope problem result certificate sources declared_gain')
                d=c['domain']
                if type(d) is not str or d not in REGISTRY:raise ValueError('no_verifier')
                spec=REGISTRY[d]
                g=bounded_int(c['declared_gain'],-10000,10000)
                if self.stage==0:
                    if g<1:raise ValueError('claimed_no_gain')
                    gain+=g;continue
                actual=spec.verify(c['problem'],c['result'],c['certificate'],budget,self.stage>=2)
                if actual<1:raise ValueError('no_gain')
                if self.stage>=2 and actual!=g:raise ValueError('gain_mismatch')
                if self.stage>=3:
                    if c['scope']!=spec.scope:raise ValueError('unsupported_scope')
                    if c['sources']!=[]:raise ValueError('unverified_sources')
                    h=canonical(d,c['problem'],c['result'])
                    if h in self.known or h in pending:unsupported=True
                    pending.add(h)
                    if self.stage>=4 and problem_key(d,c['problem']) not in self.approved:
                        return Evaluation('unanchored','reference_not_approved',work=budget.used)
                gain+=actual
            if unsupported:return Evaluation('duplicate','known_semantic_key',0,len(cs),budget.used)
            self.known.update(pending)
            return Evaluation('verified','bounded_claims_only',gain if len(cs)==1 else 0,len(cs),budget.used)
        except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError) as e:
            reason=str(e) if isinstance(e,ValueError) else 'invalid_structure'
            return Evaluation('rejected',reason[:80],work=budget.used)

def problem_key(domain,problem):
    if domain=='algorithms':
        problem={'n':problem['n'],'edges':sorted(problem['edges'])}
    return digest([domain,problem])
