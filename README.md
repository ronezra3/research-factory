# Research Factory

## Computationally Verifiable Science (v2 experimental branch)

[Architecture and experiment report](docs/science-v2.md) · [attack results](results/science-v2.json) · [miner study](results/science-v2-miners.json) · [model utility](results/science-v2-uplift.json)

The proposed successor to the mathematics-only submission contract is an open typed scientific claim envelope with checker dispatch, conditional verification, independent reference eligibility and confidential signed receipts. Run `python -m unittest discover -s tests -p test_science.py`, `python -m science.experiment`, `python -m science.miner_study`, and `python -m science.uplift`. The latter two use NumPy. The v1 Lean pipeline remains unchanged; no production weights or royalties are enabled for v2. Subsequent experimental stages add reusable-rule discovery, generalized novelty, proof-trace citations, empirical claims and structured-knowledge transfer. See the architecture notes for reproduction commands.

[Operator console](docs/console.html) · [Testnet preview and deployment limits](docs/operations.md)

Local Python reference implementation for a proposed mathematical research subnet. Each miner chooses their own topic. The initial experiment tests whether a submitted theorem can be checked and its dependencies accounted for without exposing its proof in the validator receipt.

Read [the product specification](SPEC.md), [architecture](ARCHITECTURE.md), [limitations](THREAT_MODEL.md) and [implementation status](ROADMAP.md). Use only public examples. No live network, tokens or production privacy guarantees.

## Research Frontier 4 · proof reuse and royalties

[Study and replay](docs/chains.md) · [Download the English explorer](docs/chains.html) · [Scores and ledger](results/chain-study.json)

Three frozen models attempted 48 goals in 12 contexts. Varied examples yielded 84 chain-qualified solutions against 37 for repeated examples. Three example effects survived Holm correction. The signed ledger simulation credited $3,630 to historical contributors across 121 hypothetical sales. No money moved.

## Research Frontier 3 · Lean tactics

[Paired study and replay](docs/tactics.md) · [Hebrew proof explorer](docs/tactics.he.html) · [Machine-readable results](results/tactics.json)

Qwen generated 2,496 tactic scripts across 192 questions and 13 contexts. Lean accepted 92 solutions with research demonstrations and five with repeated examples. Four of eight conditional removal effects passed Holm correction. No context solved a conjunction. This synthetic evaluation grants no rewards.

## Free Lean proofs

[Generation protocol and results](docs/free.md) · [Interactive Hebrew proof comparison](docs/free.he.html) · [Net rewards](royalties/net.py)

Qwen2.5-Coder-0.5B generated complete single-line proof terms for 24 new statements per context. Lean accepted six with composite examples, two with repetitive examples and eight with diverse elementary examples. Confidence and novelty gates withheld all rewards. This free-generation study supersedes the answer menu for new comparisons.

## Research Frontier

[Local two-miner contest](docs/frontier.md) · [Interactive Hebrew report](docs/frontier.he.html) · [Primary results](results/frontier.json) · [Sensitivity results](results/frontier-sensitivity.json)

On 192 fresh goals with balanced answer positions, Qwen2.5-Coder-0.5B averaged 60.375 correct rule selections after composite examples versus 48 with repetitive examples. A third, diverse elementary control scored 70.3125. These are constrained rule choices for Lean-verified proofs.

## Individual knowledge impact

Read the [four-example study](docs/unit-study.md) and download the [interactive Hebrew report](docs/unit-impact.he.html). Two Transformer runs changed exact completion by +0.29 and +0.83 percentage points. Every individual accuracy interval includes zero. A separate [signed private simulation](tests/test_individual_worker.py) verifies submitted examples and keeps per-unit attribution inside the worker.

## Local language experiments

[Study design and measured results](docs/language-study.md) · [First experiment](results/proof-lm-v1.json) · [Independent follow-up](results/proof-lm-v2.json)

Run `python language_study.py` to compare GRU and Transformer proof completion from scratch. Run `python confirmation.py` to test balanced argument order on new three-digit inputs. Both use synthetic, kernel-verified references and require no online inference, wallet or GPU. Results measure completion of two templates. No novelty or reward follows from those scores.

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
* **Experimental** — Lean 4.19 with Mathlib.Data.Nat.Basic accepts natural-number equalities, inequalities, one hypothesis and explicit induction. See [accepted Lean forms](docs/lean.md). Proofs are restricted term applications from the allowlist in verifier. The checker requires zero axioms, compares direct proof constants to declared references and flags some trivial statements. The local registry rechecks its full history. It blocks repeated canonical statements, including alternative proofs. A library match is a review flag. Absence of a match cannot establish novelty.
* **CPU research pilot** — [the integration test](tests/test_pilot.py) signs a miner submission, reopens an encrypted SQLite vault, checks the theorem, trains paired control and candidate models, then verifies an aggregate receipt. Unreviewed novelty blocks payments.
* **Separate local components** — conditional S3 storage, offline SDK intents, challenge-bound licenses, an accrual ledger, a threshold-controlled release rehearsal and independent plaintext verification.

## Reproduce the measurement experiment

Run `python study.py` with the environment above. Each split requires 32 small model fits. A positive number means lower mean squared error than the matched control. The model learns two coefficients for addition. Results say nothing about language-model reasoning, scientific originality or commercial pricing. Each execution uses a new secret for the synthetic splits. Pass a fixed private seed to `study(secret, epoch)` to reproduce an experiment locally.

Read [protocol details](docs/protocol.md) and [the SN120 review](docs/affine.md). See [remaining deployment requirements](ROADMAP.md) before using any external service.

## Run a complete local epoch

```sh
python simulate.py
```

Two independent test keys submit public arithmetic examples. The script creates temporary private databases, constructs offline Bittensor commitments, retries a submission, reopens the queue, checks proofs, fits the models and verifies worker receipts. Expect two verified units and 32 fits. The unreviewed novelty flag keeps credits at zero. The temporary databases are removed when the command exits. No wallet or cloud account is required.

For the separate customer workflow, run `python -m pytest -q tests/test_market.py`. A test signing key supplies a synthetic payment confirmation. A training-only grant must reject download attempts and return only aggregate metrics. No money changes hands.

[Hebrew experiment report](docs/language-report.he.html) · Download the HTML file and open it locally.

## Trace knowledge and revenue

Run `python citation_study.py` for a three-epoch Lean example with matched training, per-unit Data Shapley, historical proof dependencies and signed synthetic sale reconciliation. Run `python impact_report.py` for the language-model attribution replay. See the [method and limitations](docs/citations.md) and [interactive Hebrew report](docs/citations.he.html).
