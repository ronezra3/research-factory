import unittest
from science.academic import *
from science.academic_v4 import *
from science.closure import ClosureIndex
from science.paper_gate import PaperGate
from science.empirical import EmpiricalLab,scientist
class AcademicTest(unittest.TestCase):
    def test_scope_and_citation(self):
        v=GeneralizedValidator()
        p=proposal('quantum',('S','S'),('Z',),v.corpus)
        self.assertTrue(v.evaluate(dumps(p)).eligible)
        p['scope']='unsupported'
        self.assertFalse(v.evaluate(dumps(p)).eligible)
    def test_generalized_duplicate_even_correct_citation(self):
        r=Rule('algorithms',('01','02','01'),('01','02'))
        v=GeneralizedValidator(seed_rules()+[r])
        for e in embeddings(r):
            if e.id==r.id:continue
            p=proposal(e.domain,e.left,e.right,{})
            p['proof'][0]['ref']=r.id;p['citations']=[r.id]
            x=v.evaluate(dumps(p))
            self.assertTrue(x.verified and x.citations_ok)
            self.assertFalse(x.eligible)
    def test_historical_padding(self):
        v=GeneralizedValidator();h=next(r for r in seed_rules() if r.domain=='quantum')
        p=proposal('quantum',('H','H','S','S'),('Z',),v.corpus,
            [{'at':0,'left':['H','H'],'right':[],'ref':h.id},{'at':0,'left':['S','S'],'right':['Z'],'ref':''}])
        x=v.evaluate(dumps(p));self.assertTrue(x.verified and x.citations_ok);self.assertFalse(x.eligible)
        self.assertEqual(x.reason,'derived_requires_marginal_ablation')
    def test_index_equivalence(self):
        r=seed_rules();i=ClosureIndex('quantum',r)
        for w in itertools.product(ALPHABETS['quantum'],repeat=4):
            self.assertEqual(len(i.reduce(w,Budget(5000))),len(find_shorter('quantum',w,r,Budget(5000))))
    def test_multidisciplinary_paper(self):
        v=GeneralizedValidator()
        a=proposal('quantum',('S','S'),('Z',),v.corpus)
        b=proposal('algorithms',('01','02','01'),('01','02'),v.corpus)
        p={'version':5,'title':'public synthetic','claims':[{'kind':'reusable_rule','artifact':x} for x in [a,b]]}
        q=PaperGate(reusable=v).evaluate(dumps(p))
        self.assertTrue(q.eligible_for_utility_test);self.assertFalse(q.payable)
        duplicate={'version':5,'title':'duplicate','claims':[{'kind':'reusable_rule','artifact':a}]*2}
        self.assertFalse(PaperGate(reusable=v).evaluate(dumps(duplicate)).eligible_for_utility_test)
        p['claims'][1]['artifact']['scope']='wrong'
        self.assertFalse(PaperGate(reusable=v).evaluate(dumps(p)).eligible_for_utility_test)
    def test_empirical_reproduction_and_tamper(self):
        lab=EmpiricalLab('iris',42);p=scientist(lab,3,5)[0]
        x=lab.verify(dumps(p));self.assertTrue(x['dev_verified'])
        p['source']='forged';self.assertEqual(lab.verify(dumps(p))['status'],'rejected')
