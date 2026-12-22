# Threat model

Miners can submit malicious proofs, aliases, forged edges or copied work. Treat syntax, time, memory and graph size as separate controls. Independent wallets may collude. Excluding direct self-payment cannot establish common ownership.

An object administrator can delete or replay records. Bind a trusted manifest to the object and epoch. A compromised worker or host can read memory and manipulate scores. Local signatures authenticate a signer only. Ordinary validators must never run the worker in production. Require fresh attestation bound to the session and policy before unwrapping any keys.

Residual risks include timing and size leakage, hidden benchmark inference, rollback, compromised build dependencies, hardware side channels and redistribution by licensed buyers. Keep benchmarks and rejected work out of release inventories. Require independent review of the whole inventory before any irreversible publication.

## Current isolation limits

The macOS subprocess has CPU and wall-clock limits, a Lean heartbeat budget and a sandbox profile that permits file reads and Mach lookups. It does not enforce a hard memory cap. Linux adds an address space limit and bubblewrap, with the host mounted read-only. Neither environment is suitable for hostile code or private data. Use a dedicated disposable VM with minimal read mounts, bounded output, audited resource quotas and external key authorization before opening admission. The simulated vault combines encrypt and decrypt capabilities in one process. Its in-memory revocation cannot erase prior copies.
