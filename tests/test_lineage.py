from verifier import verify


def test_formal_lineages_in_two_domains():
    from frontier.lineage import library, tasks

    previous = library()
    rows = tasks("example")
    assert len(rows) == 48 and len(set(u.statement for u in rows)) == 48
    audit = verify(previous + rows, 120)
    assert all(r.graph_matches and not r.axioms for r in audit.values())
    assert audit["group"].dependencies == ("split",)
    assert set(audit["triple"].dependencies) == {"bit", "pair"}


def test_chain_uses_actual_references_and_rejects_broken_history():
    from frontier.lineage import library, tasks
    from frontier.judge import dependency_checks
    from dataclasses import replace
    import pytest

    u = tasks("test")[0]
    pairs = [
        (replace(u, dependencies=("bit",)), u.proof),
        (u, "by exact RF.trial0 n"),
        (u, "by exact RF.fake n"),
    ]
    assert dependency_checks(pairs, library()) == [("split",), None, None]
    with pytest.raises(ValueError):
        dependency_checks(pairs, [r for r in library() if r.name != "split"])


def test_offline_verification_does_not_need_package_resolution(monkeypatch):
    from protocol import Unit
    import os
    import subprocess
    from pathlib import Path

    prefix = subprocess.check_output(["lean", "--print-prefix"], text=True).strip()
    monkeypatch.setenv("RF_LEAN_BINARY", str(Path(prefix) / "bin" / "lean"))
    monkeypatch.setenv("PATH", str(Path(os.sys.executable).parent))
    assert verify([Unit("local", "n + 0 = n", "rfl", "identity")])["local"].axioms == ()


def test_signed_sale_deduplicates_two_paths_and_ignores_a_bypass(tmp_path):
    from frontier.chain_report import account
    from frontier.lineage import library

    graph = {r.name: r.dependencies for r in library()}
    results = account(
        tmp_path, graph, {"test.research": [(3, ("triple",)), (3, ("bit",)), (3, ())]}
    )
    trial = results["test.research"]
    assert trial["orders"] == 1
    assert trial["balances"] == {
        "research": 7000,
        "Dina": 1000,
        "Eli": 1000,
        "Faye": 1000,
    }
    assert trial["replays_blocked"] == 1


def test_published_trial_replays():
    from hashlib import sha256
    from pathlib import Path
    import json
    from frontier.chain_report import summarize

    root = Path(__file__).resolve().parents[1]
    rows = [
        json.loads(line)
        for line in (root / "results/chains.jsonl").read_text().splitlines()
    ]
    assert (
        sha256(rows[0]["seed"].encode()).hexdigest()
        in (root / "docs/chains.md").read_text()
    )
    audit = json.loads((root / "results/chain-audit.json").read_text())
    report = summarize(rows, audit)
    assert report == json.loads((root / "results/chain-study.json").read_text())
    sales = list(report["synthetic_usd_cents"].values())
    assert sum(r["orders"] for r in sales) == 121
    assert all(r["orders"] == r["replays_blocked"] for r in sales)
    assert sum(r["royalty"] for r in sales) == 363000
    assert {k for k, v in report["units"].items() if v["holm"] < 0.05} == {
        "coder.u0",
        "coder.u3",
        "math.u3",
    }


def test_explorer_matches_public_trial():
    from pathlib import Path
    from frontier.chain_explorer import render

    root = Path(__file__).resolve().parents[1]
    assert render(root) == (root / "docs/chains.html").read_text()
