import unittest
from science.lab import make_problem, scientist, mutate, paper
from science.validator import Validator
from science.schema import dumps

class ScienceTest(unittest.TestCase):
    def test_specialists_and_corruptions(self):
        for d in ('algorithms','physics','biology','quantum'):
            problem=make_problem(d,19)
            c=scientist(d,problem)
            self.assertEqual(Validator(3).evaluate(dumps(paper([c]))).status,'verified')
            self.assertNotEqual(Validator(3).evaluate(dumps(paper([mutate(c,'wrong_result')]))).status,'verified')
    def test_missing_verifier(self):
        c=scientist('algorithms',make_problem('algorithms',1))
        c['domain']='unknown'
        self.assertNotEqual(Validator(3).evaluate(dumps(paper([c]))).status,'verified')
    def test_duplicate(self):
        c=scientist('algorithms',make_problem('algorithms',1))
        v=Validator(3)
        self.assertEqual(v.evaluate(dumps(paper([c]))).status,'verified')
        self.assertEqual(v.evaluate(dumps(paper([c]))).status,'duplicate')
    def test_bounds(self):
        v=Validator(3)
        self.assertEqual(v.evaluate(b' '*100001).status,'rejected')
        self.assertEqual(v.evaluate(b'{"version":2,"version":2}').status,'rejected')

class WorkerTest(unittest.TestCase):
    def test_private_roundtrip_and_binding(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from storage import Vault
        from science.worker import Policy,root,PrivateWorker,submission_message,verify_receipt
        from science.validator import problem_key
        from dataclasses import replace
        from cryptography.exceptions import InvalidSignature
        authority,miner,worker=[Ed25519PrivateKey.generate() for _ in range(3)]
        p=make_problem('algorithms',41); c=scientist('algorithms',p)
        approved=[problem_key('algorithms',p)]
        policy=Policy(1,root(approved),root([]))
        objects={};vault=Vault(objects);raw=dumps(paper([c]))
        manifest=vault.put('public-synthetic-test',raw)
        self.assertNotIn(raw,objects.values())
        w=PrivateWorker(policy,authority.sign(policy.message()),authority.public_key(),{'m':miner.public_key()},worker,vault,approved)
        sig=miner.sign(submission_message(policy,manifest,'m'))
        r,rs=w.evaluate('m',manifest,sig)
        self.assertEqual(verify_receipt(r,rs,worker.public_key(),policy,manifest,'m').status,'verified')
        self.assertNotIn(b'certificate',r.message())
        self.assertEqual(r.payout,0)
        with self.assertRaises(InvalidSignature):verify_receipt(replace(r,payout=5),rs,worker.public_key(),policy,manifest,'m')
        with self.assertRaises(ValueError):w.evaluate('m',manifest,sig)
    def test_reference_gate_distinguishes_conditional_truth(self):
        from science.validator import problem_key
        c=scientist('algorithms',make_problem('algorithms',7))
        raw=dumps(paper([mutate(c,'baseline_padding')]))
        self.assertEqual(Validator(3).evaluate(raw).status,'verified')
        self.assertEqual(Validator(4,approved=[problem_key('algorithms',c['problem'])]).evaluate(raw).status,'unanchored')
    def test_deny_arbitrary_claims_and_resources(self):
        from science.schema import Limits
        from science.validator import problem_key
        c=scientist('physics',make_problem('physics',7))
        approved=[problem_key('physics',c['problem'])]
        self.assertEqual(Validator(4,Limits(work=1),approved=approved).evaluate(dumps(paper([c]))).status,'rejected')
        self.assertEqual(Validator(4,approved=approved).evaluate(dumps(paper([c,c]))).status,'duplicate')
    def test_atomic_registry(self):
        from science.validator import problem_key
        c=scientist('algorithms',make_problem('algorithms',8))
        v=Validator(4,approved=[problem_key('algorithms',c['problem'])])
        self.assertEqual(v.evaluate(dumps(paper([c,mutate(c,'wrong_result')]))).status,'rejected')
        self.assertEqual(v.evaluate(dumps(paper([c]))).status,'verified')

if __name__=='__main__': unittest.main()
