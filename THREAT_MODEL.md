# Threat model

Miners can submit malicious proofs, aliases, forged edges or copied work. Treat syntax, time, memory and graph size as separate controls. Independent wallets may collude. Excluding direct self-payment cannot establish common ownership.

An object administrator can delete or replay records. Bind a trusted manifest to the object and epoch. A compromised worker or host can read memory and manipulate scores. Local signatures authenticate a signer only. Ordinary validators must never run the worker in production. Require fresh attestation bound to the session and policy before unwrapping any keys.

Residual risks include timing and size leakage, hidden benchmark inference, rollback, compromised build dependencies, hardware side channels and redistribution by licensed buyers. Keep benchmarks and rejected work out of release inventories. Require independent review of the whole inventory before any irreversible publication.

## Current isolation limits

The macOS subprocess has CPU and wall-clock limits, a Lean heartbeat budget and a sandbox profile that restricts content reads to system, toolchain and Lake paths but permits metadata reads and Mach lookups. It does not enforce a hard memory cap. Linux adds an address space limit and bubblewrap, with selected runtime and library directories mounted read-only. Neither environment is suitable for hostile code or private data. Use a dedicated disposable VM with minimal read mounts, bounded output, audited resource quotas and external key authorization before opening admission. The simulated vault combines encrypt and decrypt capabilities in one process. Its in-memory revocation cannot erase prior copies.

## External dependencies

The local broker consumes a signed verdict from an assumed trusted verifier. It does not validate vendor hardware certificates or establish a protected channel. Nonce consumption and grant revocation live in process memory. Disk key rotation cannot erase old backups. S3 conditional upload was exercised against the SDK stub only. The object adapter alone does not persist the in-memory vault's key map.

Release approval assumes a trusted operator, a reliable clock, a complete upstream inventory and a single running coordinator. A signed hash chain allows detection of edits to an exported bundle but cannot prevent rollback across processes. The release method returns a local bundle. It has no external publication target. The downloadable license mode cannot prevent redistribution by the recipient.

Training-only customer results still carry inference risk. Do not issue repeated unrestricted queries on sensitive cohorts. The synthetic customer test has no privacy budget or external billing system. Before deployment, add a durable query ledger, aggregate disclosure policy, reviewer-controlled entitlement issuance and per-tenant isolation.
