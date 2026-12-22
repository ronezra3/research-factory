import pytest
from verifier.archive import Archive
from storage.disk import DiskVault
from secrets import token_bytes
from protocol import Package, Unit, Policy
from miner import submit


def test_cross_epoch_reuse_replay_and_alternate_proof(tmp_path):
    v = DiskVault(tmp_path / "sealed", token_bytes(32))
    p = tmp_path / "registry"
    a = Unit("lemma", "a + b = b + a", "Nat.add_comm a b", "data")

    def package(name, epoch, u):
        return submit(v, Package(name, epoch, "CC0", name, (u,)))

    first = package("alice", 1, a)
    ref = Archive(p, v).register(first, Policy(1))[0]
    assert ref.library_match
    b = Unit(
        "lemma",
        "a + b + c = b + a + c",
        f"congrArg (fun t => t + c) (RF.{ref.uid} a b)",
        "reuse",
        (ref.uid,),
    )
    second = Archive(p, v).register(package("bob", 2, b), Policy(2))[0]
    parents, owners = Archive(p, v).graph()
    assert parents[second.uid] == (ref.uid,) and owners[ref.uid] == "alice"
    with pytest.raises(ValueError, match="duplicate"):
        Archive(p, v).register(first, Policy(1))
    other = Unit("alt", "x + y = y + x", "Eq.symm (Nat.add_comm y x)", "other")
    assert (
        Archive(p, v).review(package("cat", 3, other), Policy(3))[0].classification
        == "alternate-proof candidate"
    )
    assert len(Archive(p, v).graph()[0]) == 2
    assert a.proof.encode() not in p.read_bytes()
