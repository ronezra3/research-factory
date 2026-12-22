# Issue backlog

Each task links to its live GitHub issue. The roadmap lists phase exit criteria.

## [#1 P1 • Authenticate miner admission and persist the queue](https://github.com/ronezra3/research-factory/issues/1)
Bind signed commitments to authenticated identities and policy hashes. Race concurrent retries, restart the worker, and prove no replay or quota bypass. Add rate limiting before decryption.

## [#2 P1 • Harden encrypted storage and accounting](https://github.com/ronezra3/research-factory/issues/2)
Implement conditional immutable S3 writes and external key wrapping. Test deletion, rollback and revocation. Compare per-unit versus capped per-author royalties on synthetic DAGs.

## [#3 P2 • Isolate hostile proof checking](https://github.com/ronezra3/research-factory/issues/3)
Run a pinned guest with read-only library mounts, strict memory, CPU and output budgets and denied networking. Check malicious fixtures and verify no private input reaches diagnostics.

## [#4 P2 • Expand the private registry](https://github.com/ronezra3/research-factory/issues/4)
Namespace persistent IDs across miners. Index formal statements, classify alternate proofs, compare against a versioned literature corpus and measure false positives. Avoid sending embargoed queries to external services.

## [#5 P3 • Measure marginal utility](https://github.com/ronezra3/research-factory/issues/5)
Pin model, tokenizer, equal-compute controls and hidden formal benchmarks. Compare exact Shapley against sampled estimates and publish confidence intervals on public fixtures.

## [#6 P4 • Bind attestation to key access](https://github.com/ronezra3/research-factory/issues/6)
Evaluate confidential CPU and GPU options. Deny unknown measurements and stale challenges. Test receipt replay and benchmark leakage.

## [#7 P5 • Require complete threshold-authorized release](https://github.com/ronezra3/research-factory/issues/7)
Exercise signed freeze, embargo expiry and independent approvals with disposable data. Reject omitted objects, premature approvals and repeated requests.

## [#8 P6 • Validate the competition layer on testnet](https://github.com/ronezra3/research-factory/issues/8)
Review Affine SN120 documentation, history and deployed implementation before choosing SDK and weight logic. Simulate collusion and inactive royalty recipients before network operations.

## [#9 P7 • License access and settle royalties](https://github.com/ronezra3/research-factory/issues/9)
Implement customer authorization, private training sessions and an idempotent settlement ledger. Reconcile payouts and test customer revocation.
