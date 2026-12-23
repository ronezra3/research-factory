from fractions import Fraction
from royalties.citations import distribute


def test_unique_prior_units_with_multiple_paths_and_common_owners():
    parents = {
        "new": ("a", "b", "shared", "alias"),
        "a": ("shared",),
        "b": ("shared",),
        "shared": (),
        "alias": (),
    }
    owners = {"new": "lab", "a": "alice", "b": "alice", "shared": "bob", "alias": "lab"}
    result = distribute(10000, {"new": 1}, parents, owners, 3000)
    assert result.balances() == {"lab": 7000, "alice": 1500, "bob": 1500}
    assert len([r for r in result.lines if r.citation == "shared"]) == 1
    assert not any(r.citation == "alias" for r in result.lines)
    assert result.reserve == 0
    assert {r.citation for r in result.lines if r.distance} == {"a", "b", "shared"}


def test_negative_zero_and_fractional_utility():
    parents = {"red": (), "blue": (), "bad": ()}
    owners = {u: u for u in parents}
    out = distribute(
        100,
        {"red": Fraction(1, 3), "blue": Fraction(2, 3), "bad": -3},
        parents,
        owners,
        3000,
    )
    assert out.balances() == {"red": 33, "blue": 66} and out.reserve == 1
    assert distribute(100, {"red": 0}, parents, owners, 3000).reserve == 100


def test_end_to_end_lean_lineage_and_true_coalition_utility(monkeypatch):
    import citation_study

    original = citation_study.assess

    def check(*args, **kwargs):
        report = original(*args, **kwargs)
        assert report.weights == report.impact.weights()
        return report

    monkeypatch.setattr(citation_study, "assess", check)
    r = citation_study.study()
    assert r["evaluations"] == 32
    assert r["lineage_table_lookups"] == 128
    lineage = r["fixed_proof_availability"]
    assert set(lineage) == {"commute", "shift", "first", "second"}
    assert lineage["shift"]["shapley"] == lineage["second"]["shapley"]
    assert r["credits"] == {"alice": 1500, "bob": 1500, "carol": 7000}
    assert r["unit_impact"]["first"]["shapley"] < 0
    assert r["unit_impact"]["second"]["shapley"] > 0
    assert {row["distance"] for row in r["credits_detail"]} == {0, 1, 2}
    assert r["profit"]["reserve"] == 0
    assert all(row["source"] == "second" for row in r["credits_detail"])


def test_authorization_binds_assessment_and_policy():
    from dataclasses import replace
    import pytest
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from confidential_worker.citations import Assessment
    from royalties.profit import ProfitEvent

    worker = Ed25519PrivateKey.generate()
    report = Assessment("a" * 64, None, {"u": 1}, {"u": ()}, {"u": "owner"}, 3000)
    sale = ProfitEvent("id", "USD", 120, 20, report.basis, 3000)
    for wrong in (replace(sale, basis="b" * 64), replace(sale, bps=0)):
        with pytest.raises(ValueError, match="assessment"):
            report.authorize(wrong, worker)
    assert report.authorize(sale, worker)[0].balances() == {"owner": 100}


def test_sale_requires_authenticated_epoch_links_when_grouping_aliases():
    import pytest
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from royalties.citations import Beneficiaries

    key = Ed25519PrivateKey.generate()
    owners = {"new": "miner", "a": "retired", "b": "backup", "c": "second"}
    links = Beneficiaries(
        4,
        (
            ("backup", "retired"),
            ("miner", "miner"),
            ("retired", "retired"),
            ("second", "miner"),
        ),
    )
    signature = key.sign(links.message())

    def resolve(epoch, pub):
        return links.resolve(epoch, owners, signature, pub)

    assigned = resolve(4, key.public_key())
    assert distribute(
        100, {"new": 1}, {"new": ("a", "b", "c"), "a": (), "b": (), "c": ()}, assigned
    ).balances() == {"miner": 70, "retired": 30}
    with pytest.raises(ValueError):
        resolve(5, key.public_key())
    with pytest.raises(InvalidSignature):
        resolve(4, Ed25519PrivateKey.generate().public_key())


def test_sale_weights_ignore_declaration_match(monkeypatch):
    """Synthetic accounting fixture; no claim of actual proof verification."""
    from types import SimpleNamespace
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from confidential_worker import citations
    from protocol import Unit, Package, Policy
    from miner import submit
    from storage import Vault
    from verifier.archive import namespace
    from royalties.citations import Beneficiaries

    policy = Policy(42, training_steps=2, benchmark_steps=8)
    first = Unit("first", "2 + 8 = 10", "rfl", "2 + 8 = 10")
    second = Unit("second", "7 + 3 = 10", "rfl", "7 + 3 = 10", ("old",))
    vault = Vault({})
    obj = submit(vault, Package("lab", 42, "CC0", "lab", (first, second)))
    a, b = [u.name for u in namespace(obj, [first, second])]
    # Both proofs use old, but the first declaration omits that dependency.
    graph = {a: ("old",), b: ("old",), "old": ()}
    owners = {a: "lab", b: "lab", "old": "retired"}
    archive = SimpleNamespace(vault=vault, graph=lambda: (graph, owners))
    controls = [
        Unit("controlA", "2 + 3 = 5", "rfl", "2 + 3 = 5"),
        Unit("controlB", "4 + 6 = 10", "rfl", "4 + 6 = 10"),
    ]
    holdout = [Unit("hidden", "8 + 8 = 16", "rfl", "8 + 8 = 16")]
    key = Ed25519PrivateKey.generate()
    snapshot = Beneficiaries(42, (("lab", "lab"), ("retired", "retired")))
    # Isolate accounting from Lean and training with deterministic test inputs.
    monkeypatch.setattr(citations, "verify", lambda *args: None)
    monkeypatch.setattr(
        citations, "score",
        lambda rows, *args: 100 * sum(row in ((2, 8, 10), (7, 3, 10)) for row in rows),
    )
    report = citations.assess(
        archive, obj, policy, controls, holdout, snapshot=snapshot,
        signature=key.sign(snapshot.message()), authority=key.public_key(),
    )
    assert report.weights == {a: 100, b: 100}
    assert report.split(1000).balances() == {"lab": 700, "retired": 300}
