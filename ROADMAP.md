# Delivery gates

| Phase | Exit evidence still required |
|---|---|
| 1 Protocol | Persistent replay protection across concurrent workers, signed identity binding, calibrated budgets |
| 2 Verification | Isolated hostile-input trials, larger Mathlib corpus, semantic and literature comparison |
| 3 Utility | Freeze model and tokenizer, match control compute, rotate verified hidden holdouts, estimate uncertainty and compare permutation estimates to exact Shapley |
| 4 Confidentiality | Attest CPU and GPU measurements, deny stale key requests, demonstrate key rotation and log redaction |
| 5 Release | Freeze signed inventory, enforce 90-day default embargo and threshold approvals, test replay and partial publication failures |
| 6 Testnet | Review Affine SN120 history and current code, pin Bittensor SDK, replay signed results and test Sybil incentives before deployment |
| 7 Commercial | Enforce licensed access, settle inactive authors, audit monitoring and irreversible public releases |

Phases 3–7 are proposed. See SPEC.md for full requirements.

## Local baseline

Phase 1 has an executable single-process simulator. Phase 2 verifies a restricted Lean fragment and compares proof dependencies and imported theorem types. Both phases remain open for the gates above. The local macOS run passed 27 tests and a two-unit demo. The [first hosted macOS run](https://github.com/ronezra3/research-factory/actions/runs/50945248799) passed the suite and demo on commit 4d713ea.

[Task breakdown and acceptance criteria](docs/issues.md)
