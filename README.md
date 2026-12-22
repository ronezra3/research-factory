# Research Factory

Local Python reference implementation for a proposed mathematical research subnet. Each miner chooses their own topic. The initial experiment tests whether a submitted theorem can be checked and its dependencies accounted for without exposing its proof in the validator receipt.

Read [the product specification](SPEC.md), [architecture](ARCHITECTURE.md), [limitations](THREAT_MODEL.md) and [implementation status](ROADMAP.md). Use only public examples. No live network, tokens or production privacy guarantees.

## Run locally

Tested with Python 3.13 and the pinned Lean toolchain on Apple Silicon. Install Python and elan, then run these commands from the repository root. Lake fetches the pinned Mathlib dependencies. Only the required subset of compiled modules is downloaded.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
elan toolchain install "$(cat lean-toolchain)"
MATHLIB_NO_CACHE_ON_UPDATE=1 lake build cache
lake env lean --run .lake/packages/mathlib/Cache/Main.lean get Mathlib.Data.Nat.Basic
python -m pytest -q
python demo.py
```

The demo submits two public equalities. Expect two verified units, two matching graphs and a validated signature. Each run generates new ephemeral keys. Linux support via bubblewrap is experimental. Missing isolation fails the check.

## Scope

* **Implemented locally** — signed policies, bounded queue, encrypted in-memory objects, dependency ordering, integer royalty allocation and aggregate verification receipts.
* **Experimental** — Lean 4.19 with Mathlib.Data.Nat.Basic accepts equalities over natural numerals and optionally one variable n. Proofs are restricted term applications from the allowlist in verifier. The checker requires zero axioms, compares direct proof constants to declared references and flags some trivial statements. The local registry rechecks its full history. It blocks repeated canonical statements, including alternative proofs. A library match is a review flag. Absence of a match cannot establish novelty.
* **Proposed** — network identity, broad novelty review, model utility, historical settlement, hardware isolation, licensing, threshold release and a live Bittensor subnet.

See [protocol details](docs/protocol.md) for exact assumptions. Empty packages reserve future module boundaries.
