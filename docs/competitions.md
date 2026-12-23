# Research Factory: modular research competitions (sub-networks)

## Design

One Bittensor subnet (one netuid), multiple logically independent, versioned competitions.
A competition is not a separate native Bittensor subnet. Each can have its own participant roster,
scientific domain, input schema, verification rules, benchmarks, scoring, attribution and operational
resources. Only the parent subnet combines normalized scores for Bittensor. No raw scores from
different scientific domains are compared.

    Math research worker     Future computational biology worker
         | signed result             | signed result
         v                           v
    domain verifier/replay      domain verifier/replay
         |                           |
    normalize within budget     normalize within budget
         +------------+--------------+
                      |
              exact parent weights
                      |
          future quorum + Bittensor adapter

## Local control plane

The new optional `competitions/` package is independent of Lean, PyTorch, Bittensor and any
specific scientific discipline. It does not replace the existing math worker or current testnet
integration. The following is implemented as a runnable offline reference, not a production deployment.

- **Release.** A signed, immutable competition manifest contains netuid, permanent competition ID,
  monotonically increasing revision, effective parent epoch, adapter identifier, SHA-256
  commitments to the adapter artifact and its configuration, approved worker public key and
  enabled/paused status. Operators publish a new revision to update, pause or resume a competition.
  Existing rounds are never rewritten. Publishing a new revision in one competition does not
  change another competition's release.
- **Context.** Pin the enrolled UID/hotkey roster and exact release for each parent epoch.
  The context digest is included in signed results. Each competition receives its own namespace.
  Storage, queue, worker resource allocations and key isolation must use that namespace in
  production; the registry is a local metadata database, not a security sandbox.
- **Budget.** An authority signs the parent allocation in integer basis points (total 10,000).
  Freeze exactly one allocation per parent epoch before evaluating; each entry binds an exact
  competition context. Different epochs can assign different budgets without changing adapters.
  The plan prevents duplicate entries and conflicting UID/hotkey identities across contests.
- **Adapter.** Implement `evaluate(context, configuration, private_inputs)` inside the isolated
  worker and return a Result plus approved public evidence bytes. Implement
  `replay(context, result, public_evidence)` for independent verification of the evidence using
  the competition's rules. Register trusted adapter implementations explicitly by name and artifact
  digest. The worker checks the signed release, frozen budget, config hash, worker identity, result
  coverage and commitment. It never executes a miner-chosen module. Provision separate processes,
  resource limits and independent key authorization before handling confidential data.
- **Aggregation.** Verify signed competition results, their exact frozen roster, the evidence hash
  and a replay callback pinned to the release. Normalize positive utility within each competition
  and multiply by its budget. A UID may participate in multiple competitions; add its contributions.
  Exact Fraction arithmetic avoids floating-point rounding during aggregation. Output is an offline
  candidate weight vector, not authorization to broadcast.

## Emission formula

For competition c with allocation B_c (fraction of parent budget), verified score s_c,m for miner m:

    weight(m) = sum_c B_c * s_c,m / sum_n s_c,n

The scores can use different units. Example: math receives 70%, biology 30%. A miner wins 75% of
math and 80% of biology; their combined weight is 0.7 * 0.75 + 0.3 * 0.8 = 76.5%.
These percentages are illustrative, not defaults.

**Missing, zero-score or unavailable competition:** its share remains reserved in the offline
calculation. Other competitions retain their original shares, and a partial result can be inspected.
Because a native weight vector is normalized, broadcasting an incomplete vector would silently
inflate the other contests. The scaffold therefore refuses to produce chain weights while any
budget is reserved. Invalid signatures, malformed contexts or evidence commitments fail closed.
A production fallback (e.g. an explicitly approved carry-forward policy) requires a separate
governance decision; no implicit reallocation, burn or reserve mechanism is claimed on-chain.

## Adding a scientific discipline

1. Choose a permanent ID (e.g. `computational-biology`) and write an adapter outside the core.
2. Specify contribution schema, verifier/novelty rules, benchmark and private evidence/attribution
   format; define reproducible positive utility scores and negative/zero/invalid rules.
3. Implement worker evaluation and independent replay. Register the audited, immutable implementation
   explicitly. Hash its configuration, artifact and bind an approved worker key into a signed release.
4. Start a new round with its roster, freeze the parent budget and run evaluation.
5. Inspect signed and replayed results before parent aggregation. Updating an implementation means
   publishing a new revision for a future epoch; pausing means publishing a disabled revision.

For math, reuse existing Lean verification, dependency lineage, uplift and royalty engines via a
new adapter; their current signed protocol is not silently reinterpreted by this control plane.
For computational biology, no verification or metric is assumed yet. Candidate biology experiments
should have a separately validated benchmark capable of distinguishing simulated, computational and
experimental evidence, with safety and privacy review before private inputs can be accepted.

## Tests and remaining deployment work

Run `python -m unittest discover -s tests -p test_competitions.py -v` (or pytest).
The fixtures use synthetic scores, not scientific evidence. They exercise independent upgrades,
pause/resume boundaries, persistence, immutable epoch budgets, worker and context binding, missing
competition abstention, exact normalized weights and explicit adapter dispatch.

Before enabling real competition emissions:
- Bind the existing Math Research workflow to this adapter interface and develop the next discipline.
- Use authenticated, canonical on-chain roster snapshots and distributed registry/epoch finality.
- Enforce artifact measurements and configuration via an attested isolated worker, scoped private
  data stores and independently audited public-evidence replay. The Python mapping and SQLite
  namespace are not process isolation, a deployment system or remote attestation.
- Design consensus on aggregate results and a separately versioned Bittensor intent. Check live
  registration and permissible weights before any broadcast.
- Route scientific credit and royalties independently per competition. Define cross-domain lineage
  and licensing only once a reliable attribution method exists.
