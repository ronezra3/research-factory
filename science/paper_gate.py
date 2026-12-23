"""Unified research-paper facade; atomic eligibility, separate epistemic metrics.

The local pilot integrates versioned claim checkers; no free-form prose is
trusted as an executable scientific statement. The validators may keep an
audit of individual units even when a paper as a whole fails. No payouts.
"""
from dataclasses import dataclass,asdict
from .schema import parse,dumps,keys,Limits
from .validator import Validator
from .academic_v4 import GeneralizedValidator
@dataclass(frozen=True)
class ClaimAssessment:
    kind:str
    correctness:str
    novelty:str
    discovery:str
    citation:str
    model_uplift:str
    dependencies:tuple=()
    reason:str=''
@dataclass(frozen=True)
class PaperAssessment:
    status:str
    claims:tuple
    eligible_for_utility_test:bool
    payable:bool=False

class PaperGate:
    def __init__(self,instance=None,reusable=None,empirical=None,limits=Limits()):
        self.instance=instance;self.reusable=reusable
        self.empirical={} if empirical is None else dict(empirical);self.limits=limits
    def evaluate(self,raw):
        assessments=[]
        try:
            p=parse(raw,self.limits);keys(p,'version title claims')
            if p['version']!=5 or type(p['title']) is not str:raise ValueError('version')
            cs=p['claims']
            if type(cs) is not list or not 1<=len(cs)<=self.limits.claims:raise ValueError('claims_budget')
            staged_instance=(Validator(self.instance.stage,self.instance.limits,self.instance.known,self.instance.approved) if self.instance is not None else None)
            staged_reusable=(GeneralizedValidator(self.reusable.corpus.values(),self.reusable.limits) if self.reusable is not None else None)
            for c in cs:
                keys(c,'kind artifact')
                kind=c['kind'];a=c['artifact']
                if kind=='reusable_rule' and self.reusable is not None:
                    r=staged_reusable.evaluate(dumps(a),commit=True)
                    q=ClaimAssessment(kind,'model_relative_verified' if r.verified else 'failed',
                        'relative_to_corpus' if r.novel and r.discovery else 'not_established',
                        'new_reusable_rule' if r.discovery else 'not_established',
                        'proof_trace_verified' if r.citations_ok else 'failed',
                        'not_measured',r.dependencies,r.reason)
                elif kind=='bounded_instance' and self.instance is not None:
                    # Clone the frozen registry; rejected papers cannot poison novelty.
                    r=staged_instance.evaluate(dumps({'version':2,'title':p['title'],'claims':[a]}))
                    q=ClaimAssessment(kind,'model_relative_verified' if r.status=='verified' else 'not_established',
                        'instance_key_only' if r.status=='verified' else 'not_established',
                        'optimized_instance_not_general_discovery' if r.status=='verified' else 'not_established',
                        'no_sources_declared','not_measured',reason=r.reason)
                elif kind=='empirical_method' and a.get('dataset') in self.empirical:
                    r=self.empirical[a['dataset']].verify(dumps(a))
                    q=ClaimAssessment(kind,'reproduced_development' if r.get('dev_verified') else 'failed',
                        'method_key_only' if r.get('novel') else 'not_established',
                        'heldout_gain_confirmed' if r.get('qualified') else 'not_established',
                        'dataset_provenance_verified' if r.get('citation') else 'failed',
                        'not_measured',reason=r.get('status',''))
                else:
                    q=ClaimAssessment(str(kind),'unsupported','not_established','not_established','unknown','not_measured',reason='no_trusted_checker')
                assessments.append(q)
            qualified=all(x.correctness in ('model_relative_verified','reproduced_development') and
                          x.discovery in ('new_reusable_rule','heldout_gain_confirmed') and
                          x.citation in ('proof_trace_verified','dataset_provenance_verified') for x in assessments)
            return PaperAssessment('candidate_for_utility' if qualified else 'withheld',tuple(assessments),qualified)
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
            return PaperAssessment('rejected_envelope',tuple(assessments),False)
