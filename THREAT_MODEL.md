# Threat model

Miners can submit malicious proofs, aliases, forged edges or copied work. Treat syntax, time, memory and graph size as separate controls. Independent wallets may collude. Excluding direct self-payment cannot establish common ownership.

An object administrator can delete or replay records. Bind a trusted manifest to the object and epoch. A compromised worker or host can read memory and manipulate scores. Local signatures authenticate a signer only. Ordinary validators must never run the worker in production. Require fresh attestation bound to the session and policy before unwrapping any keys.

Residual risks include timing and size leakage, hidden benchmark inference, rollback, compromised build dependencies, hardware side channels and redistribution by licensed buyers. Keep benchmarks and rejected work out of release inventories. Require independent review of the whole inventory before any irreversible publication.
