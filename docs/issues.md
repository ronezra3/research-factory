# Issue backlog

These drafts track work that requires separate acceptance evidence.

## P1 • Authenticate miner admission and persist the queue
Bind signed commitments to authenticated identities and policy hashes. Race concurrent retries, restart the worker, and prove no replay or quota bypass. Add rate limiting before decryption.

## P1 • Harden encrypted storage and accounting
Implement conditional immutable S3 writes and external key wrapping. Test deletion, rollback and revocation. Compare per-unit versus capped per-author royalties on synthetic DAGs.

## P2 • Isolate hostile proof checking
Run a pinned guest with read-only library mounts, strict memory, CPU and output budgets and denied networking. Check malicious fixtures and verify no private input reaches diagnostics.

## P2 • Expand the private registry
Namespace persistent IDs across miners. Index formal statements, classify alternate proofs, compare against a versioned literature corpus and measure false positives. Avoid sending embargoed queries to external services.

## P3 • Measure marginal utility
Pin model, tokenizer, equal-compute controls and hidden formal benchmarks. Compare exact Shapley against sampled estimates and publish confidence intervals on public fixtures.

## P4 • Bind attestation to key access
Evaluate confidential CPU and GPU options. Deny unknown measurements and stale challenges. Test receipt replay and benchmark leakage.

## P5 • Require complete threshold-authorized release
Exercise signed freeze, embargo expiry and independent approvals with disposable data. Reject omitted objects, premature approvals and repeated requests.

## P6 • Validate the competition layer on testnet
Review Affine SN120 documentation, history and deployed implementation before choosing SDK and weight logic. Simulate collusion and inactive royalty recipients before network operations.

## P7 • License access and settle royalties
Implement customer authorization, private training sessions and an idempotent settlement ledger. Reconcile payouts and test customer revocation.
