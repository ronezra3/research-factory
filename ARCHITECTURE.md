# Trust boundaries

[Modular competition control plane](docs/competitions.md): a parent subnet coordinates independent, versioned research competitions. Each discipline owns its verification and utility adapter; its signed epoch context and allocation are separate. The common aggregator normalizes only within each competition, then combines budget-weighted shares. This offline scaffold does not establish process isolation or change the existing math worker.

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
