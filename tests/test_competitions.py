"""Offline control-plane tests with synthetic scores. They do not verify science."""

from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from competitions import Budget, Registry, Release, Result, aggregate, digest


class CompetitionTest(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "competitions.db"
        self.authority = Ed25519PrivateKey.generate()
        self.mworker = Ed25519PrivateKey.generate()
        self.bworker = Ed25519PrivateKey.generate()
        self.reg = Registry(self.path, 42, self.authority.public_key())

    def publish(self, release):
        self.reg.publish(release, self.authority.sign(release.message()))

    def releases(self):
        math = Release(42, "math", 1, 1, "lean-uplift", "a"*64, "b"*64,
                       self.mworker.public_key().public_bytes_raw().hex())
        biology = Release(42, "biology", 1, 1, "future-sim", "c"*64, "d"*64,
                          self.bworker.public_key().public_bytes_raw().hex())
        self.publish(math)
        self.publish(biology)
        return math, biology

    def rounds(self):
        self.releases()
        math = self.reg.pin("math", 1, ((1,"key1"), (2,"key2")))
        bio = self.reg.pin("biology", 1, ((2,"key2"), (3,"key3")))
        plan = Budget(42, 1, (("biology", digest(bio), 3000), ("math", digest(math), 7000)))
        self.reg.freeze_budget(plan, self.authority.sign(plan.message()))
        return math, bio, plan

    def records(self):
        math, bio, plan = self.rounds()

        def record(ctx, key, weights):
            evidence = b"synthetic:" + repr(weights).encode()
            result = Result(digest(ctx), sha256(evidence).hexdigest(), weights)
            return result, key.sign(result.message()), evidence

        records = {"math": record(math, self.mworker, ((1,3), (2,1))),
                   "biology": record(bio, self.bworker, ((2,400), (3,100)))}
        replays = {c.release_sha256: lambda ctx, result, e:
                   e == b"synthetic:" + repr(result.weights).encode() for c in (math,bio)}
        return math, bio, plan, records, replays

    def test_release_lifecycle_is_independent_and_persistent(self):
        math, bio = self.releases()
        ctx = self.reg.pin("math",1,((1,"key1"),))
        bc = self.reg.pin("biology",1,((2,"key2"),))
        new = replace(math, revision=2, effective_epoch=2, artifact_sha256="e"*64)
        self.publish(new)
        self.assertEqual(self.reg.context("math",1)[0], ctx)
        self.assertEqual(self.reg.pin("math",2,((1,"key1"),)).release_sha256,digest(new))
        self.assertEqual(self.reg.pin("biology",2,((2,"key2"),)).release_sha256,digest(bio))
        self.publish(replace(new, revision=3, effective_epoch=3, enabled=False))
        with self.assertRaisesRegex(ValueError,"paused"):
            self.reg.pin("math",3,((1,"key1"),))
        self.assertEqual(self.reg.pin("biology",3,((2,"key2"),)).release_sha256,digest(bio))
        resumed = replace(new, revision=4, effective_epoch=4, enabled=True)
        self.publish(resumed)
        self.assertEqual(self.reg.pin("math",4,((1,"key1"),)).release_sha256,digest(resumed))
        self.assertEqual(self.reg.pin("biology",4,((2,"key2"),)).release_sha256,digest(bio))
        reopened = Registry(self.path,42,self.authority.public_key())
        self.assertEqual(reopened.context("biology",1)[0],bc)
        self.assertEqual(reopened.context("math",1)[0],ctx)
        with self.assertRaisesRegex(ValueError,"scope"):
            Registry(self.path,43,self.authority.public_key())
        with self.assertRaises(ValueError):
            self.publish(replace(math,revision=5,effective_epoch=1))

    def test_budget_normalizes_within_contest_and_combines_shared_miners(self):
        _, _, _, rows, replay = self.records()
        result = aggregate(self.reg,1,rows,replays=replay)
        self.assertEqual(dict(result.chain_weights()),
                         {1: Fraction(21,40), 2: Fraction(83,200), 3: Fraction(3,50)})
        self.assertEqual(result.reserved,0)

    def test_unavailable_competition_never_inflates_another_budget(self):
        _, bio, _, rows, replay = self.records()
        del rows["biology"]
        result = aggregate(self.reg,1,rows,replays=replay)
        self.assertEqual(dict(result.shares),{1: Fraction(21,40), 2: Fraction(7,40)})
        self.assertEqual(result.reserved,Fraction(3,10))
        self.assertEqual(result.unavailable,("biology",))
        with self.assertRaisesRegex(ValueError,"abstain"):
            result.chain_weights()

    def test_evidence_and_context_are_bound_to_the_release(self):
        math, bio, _, rows, replay = self.records()
        with self.assertRaisesRegex(ValueError,"invalid competition result"):
            aggregate(self.reg,1,{"biology":rows["math"]},replays=replay)
        r,s,e = rows["math"]
        with self.assertRaises(InvalidSignature):
            aggregate(self.reg,1,{"math":(replace(r,weights=((1,999),(2,1))),s,e)},replays=replay)
        with self.assertRaisesRegex(ValueError,"evidence digest"):
            aggregate(self.reg,1,{"math":(r,s,b"tampered")},replays=replay)
        rejected = aggregate(self.reg,1,rows,replays={**replay,bio.release_sha256:lambda *a:False})
        self.assertEqual(rejected.reserved,Fraction(3,10))
        self.assertEqual(rejected.unavailable,("biology",))

    def test_frozen_budget_and_conflicting_roster_are_rejected(self):
        math, bio, plan = self.rounds()
        altered = replace(plan, allocations=(("biology",digest(bio),4000),("math",digest(math),6000)))
        with self.assertRaisesRegex(ValueError,"frozen"):
            self.reg.freeze_budget(altered,self.authority.sign(altered.message()))
        with self.assertRaisesRegex(ValueError,"pinned"):
            self.reg.pin("math",1,((1,"key1"),))
        bad_total = replace(plan, allocations=(("math",digest(math),5000),))
        with self.assertRaisesRegex(ValueError,"10000"):
            self.reg.freeze_budget(bad_total,self.authority.sign(bad_total.message()))
        x = self.reg.pin("math",2,((1,"key1"),))
        y = self.reg.pin("biology",2,((1,"different"),))
        bad_plan = Budget(42,2,(("biology",digest(y),5000),("math",digest(x),5000)))
        with self.assertRaisesRegex(ValueError,"global identity"):
            self.reg.freeze_budget(bad_plan,self.authority.sign(bad_plan.message()))

    def test_unsigned_or_cross_subnet_release_rejected(self):
        math, _ = self.releases()
        changed = replace(math,revision=2,effective_epoch=2)
        with self.assertRaises(InvalidSignature):
            self.reg.publish(changed,self.bworker.sign(changed.message()))
        with self.assertRaisesRegex(ValueError,"subnet"):
            self.publish(replace(changed,netuid=43))

    def test_explicit_adapter_and_config_pinning(self):
        from competitions.worker import evaluate_round

        config = b"public config"
        release = Release(
            42, "future", 1, 1, "mock-adapter", "a"*64, sha256(config).hexdigest(),
            self.mworker.public_key().public_bytes_raw().hex(),
        )
        self.publish(release)
        ctx = self.reg.pin("future",1,((1,"key1"),))
        plan = Budget(42,1,(("future",digest(ctx),10000),))
        self.reg.freeze_budget(plan,self.authority.sign(plan.message()))

        class SyntheticAdapter:
            def evaluate(self, context, configuration, private_inputs):
                assert configuration == config and private_inputs == b"private fixture"
                evidence = b"public synthetic evidence"
                return Result(digest(context), sha256(evidence).hexdigest(), ((1,5),)), evidence

            def replay(self, context, result, evidence):
                return evidence == b"public synthetic evidence" and result.weights == ((1,5),)

        adapter = SyntheticAdapter()

        def run(adapters, cfg=config, worker=self.mworker):
            return evaluate_round(self.reg,"future",1,adapters=adapters,configuration=cfg,
                                  private_inputs=b"private fixture",worker=worker)

        bindings = {(release.adapter,release.artifact_sha256):adapter}
        with self.assertRaisesRegex(ValueError,"not installed"):
            run({})
        with self.assertRaisesRegex(ValueError,"configuration"):
            run(bindings,b"other")
        with self.assertRaisesRegex(ValueError,"worker identity"):
            run(bindings,worker=self.bworker)
        record = run(bindings)
        out = aggregate(self.reg,1,{"future":record},replays={ctx.release_sha256:adapter.replay})
        self.assertEqual(out.chain_weights(),((1,Fraction(1)),))

    def test_zero_score_is_reserved_and_new_release_cannot_rewrite_epoch(self):
        math, bio, plan, rows, replay = self.records()
        result, _, _ = rows["biology"]
        evidence = b"synthetic:" + repr(((2,0),(3,0))).encode()
        zero = replace(result,weights=((2,0),(3,0)),evidence_sha256=sha256(evidence).hexdigest())
        rows["biology"] = zero,self.bworker.sign(zero.message()),evidence
        result = aggregate(self.reg,1,rows,replays=replay)
        self.assertEqual(result.reserved,Fraction(3,10))
        with self.assertRaisesRegex(ValueError,"abstain"):
            result.chain_weights()
        with self.assertRaisesRegex(ValueError,"history"):
            self.publish(Release(42,"new",1,1,"mock","a"*64,"b"*64,
                                 self.bworker.public_key().public_bytes_raw().hex()))
