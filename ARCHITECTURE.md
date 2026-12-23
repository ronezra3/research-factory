# Trust boundaries

## Science v2: one paper protocol, multiple verification plugins

See [science v2](docs/science-v2.md). The original v1 pipeline below remains supported. V2 routes typed claims through a version-pinned trusted registry; an open claim may be verified conditionally, but an independent reference anchor is required for experimental utility eligibility. Miners supply data, never executable code. Private worker policy selects the checker and enforces size, structure and deterministic work limits. External validators receive only signed aggregate receipts bound to epoch, manifest and miner. Production attestation, full identity and provenance, independent novelty checks, training attribution, royalties, and public release integration remain gates; no v2 payout or chain interaction is implemented.

1. A policy authority signs an epoch and its finite budgets. The miner supplies a licensed package with named knowledge units and declares formal references separately from inspiration.
2. Encrypt locally. An object store holds ciphertext. A local worker with access to separate keys decrypts and checks admission, orders the dependency DAG and asks Lean to check propositions.
3. A private registry compares elaborated statements. Verified term references govern attribution. Record declaration discrepancies for audit; use actual verified dependencies for attribution. Graph agreement does not change utility weight. Unknown or cyclic declarations are invalid inputs.
4. The validator checks an aggregate signature against a pinned worker identity. Proof success alone authorizes no payment. A future evaluator must supply measured, confidence-adjusted utility and novelty eligibility before accounting.
5. Settlement, licensing and public release operate on separate ledgers. Never reuse settlement authority as release authority.

## Decisions

Use Python for orchestration and Lean for proof checking. Prefer a narrow grammar to arbitrary Lean uploads. Expand coverage only with regression tests. A standalone Rust key broker could reduce the trusted runtime compared with putting Python inside an enclave. Evaluate that choice against managed attestation and KMS before handling secrets.

## Reference implementation boundaries

The signed path enters protocol.inbox.Inbox and storage.disk.DiskVault. The private pilot evaluates the admitted manifest and exposes a signed verification receipt. Model diagnostics and review records stay inside the worker. The basic demo retains a smaller ephemeral path. The S3 adapter is separate from DiskVault.

The local catalog accepts an approved SKU with frozen terms and a signed processor receipt. It issues an expiring customer grant. The broker checks the requested operation before decryption. In training mode the client gets a fit count and aggregate error change. Download mode exposes plaintext by design. Local Python objects share an address space, so this is an API contract only. An untrusted customer must never be given direct access to that process.

See the [external validation plan](docs/deployment.md) for the required trust boundaries and rehearsal sequence.
