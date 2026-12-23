# Research Factory — Product and Technical Specification

## Version 2 direction — Computationally Verifiable Science

The objective is no longer limited to mathematics: use one paper format for computationally verifiable claims across disciplines. Require explicit scopes, immutable inputs, machine-checkable evidence and independent falsification by validator-controlled checkers. A valid model-relative result is not necessarily a fact about nature, novel research, or measured model uplift. Keep these decisions separate. Open submissions with no independent reference can be conditionally checked but receive no reward until the reference and evaluation are approved. Unknown verifiers fail closed. The v2 local pilot is documented in [science-v2](docs/science-v2.md); the remaining sections describe the existing v1 math implementation and common security/economic requirements. All original confidentiality and manual release requirements continue to apply.

## 1. Mission

Build Research Factory, a decentralized scientific research subnet on Bittensor.

The network incentivizes independent researchers and autonomous AI agents to generate, verify, attribute, and monetize new scientific knowledge.

The initial domain is mathematics, using formal mathematical proofs as the foundation of scientific verification.

The long-term vision is to build a decentralized, self-improving scientific research ecosystem.

## 2. Core Principles

- Open and permissionless research competition.
- Miners independently decide what to research.
- No centralized assignment of research problems.
- Scientific correctness must be formally verified.
- Each contribution must have measurable value.
- Researchers receive royalties when future research depends on their discoveries.
- Validators must not have direct access to confidential research data.
- Research data is commercially licensed during a predefined embargo period.
- All finalized datasets are eventually released publicly.
- The protocol should be auditable, reproducible, and resistant to manipulation.

## 3. Research Miners

Each miner acts as an independent research laboratory.

Miners can use any combination of:

- LLMs.
- Autonomous research agents.
- Human researchers.
- Formal theorem provers.
- Existing scientific literature.
- Previously published network research.

Every miner submits a research package containing:

- Mathematical statements.
- Formal proofs.
- Novel scientific contributions.
- Training-ready representations of the research.
- A complete declared dependency graph.
- Research metadata.
- Cryptographic commitments.
- Authorship and licensing information.

Research should be divided into individually identifiable knowledge units.

A knowledge unit represents a mathematical theorem, lemma, proof, generalization, or other meaningful formal contribution.

Logically inseparable contributions may be grouped into a single unit.

## 4. Submission Limits

Competition must operate under standardized data and compute budgets.

The initial configurable limits are:

- One research package per miner per evaluation epoch.
- Up to 8 knowledge units per package.
- Up to 16,384 training tokens.
- Up to 256 KB of research data.
- Up to 128 declared dependency edges.
- Fixed training compute budget per evaluation class.
- Fixed proof verification compute budget.
- Fixed benchmark evaluation budget.

These parameters must be configurable through a versioned, signed epoch policy.

Actual limits should be calibrated through experiments.

Implement admission control, duplicate detection, evaluation queues, timeouts, and protection against submission flooding.

## 5. Formal Mathematical Verification

Use Lean 4 and Mathlib as the initial mathematical verification environment.

Every submitted contribution must include a machine-verifiable formal proof.

The verifier must:

- Verify the proof using the Lean kernel.
- Ensure the submitted statement matches the proven proposition.
- Reject incomplete proofs.
- Reject unauthorized axioms.
- Reject circular dependencies.
- Reject unauthorized imports and unsafe execution.
- Detect vacuous results where possible.
- Extract formal dependencies from elaborated proof terms.
- Execute submissions inside an isolated, resource-limited environment.

Mathematical correctness is a mandatory eligibility requirement, not merely a scoring factor.

## 6. Scientific Novelty Verification

Build a confidential scientific knowledge registry.

Novelty verification should include:

- Exact duplicate detection.
- Canonical representation of mathematical statements.
- Semantic similarity search.
- Mathematical equivalence detection where possible.
- Comparison against Mathlib.
- Comparison against published literature and previous network research.
- Detection of trivial variations and redundant proofs.

Classify accepted contributions into:

- New theorem.
- New proof of an existing theorem.
- Generalization.
- Improved proof technique.
- New reusable mathematical lemma.

Do not claim absolute novelty relative to all human knowledge. Record the corpus and verification method used for each assessment.

LLM judgments may support discovery but must not be treated as formal mathematical proof.

## 7. Research Dependency Graph

Every miner is responsible for submitting the dependency graph of their research.

The graph represents dependencies between individual scientific knowledge units.

Validators, through the confidential verification engine, must verify:

- Every declared dependency actually exists.
- Every declared formal dependency is genuinely used.
- No material formal dependencies were omitted.
- No fake dependencies were added.
- Dependencies resolve to legitimate research identifiers.
- The graph contains no cycles.

Compare the miner's declared graph with dependencies automatically extracted from Lean.

Distinguish formally verifiable dependencies from intellectual inspiration and historical attribution, which cannot always be automatically proven.

A miner's declared graph is audit metadata only. Correctable discrepancies do not adjust the utility score; use the graph extracted from verified proof terms for attribution and royalties. Unknown or cyclic declarations still fail admission. Review suspected fabricated or omitted dependencies. Confirmed fraudulent submissions may be disqualified completely.

The global scientific dependency structure should be represented as a directed acyclic graph (DAG).

## 8. Scientific Royalties

Every accepted research contribution receives a persistent research identifier.

When new research generates economic value, part of its reward is distributed to the previous contributions it depends on.

Initial proposed distribution:

- 70% to the creator of the new contribution.
- 30% to verified historical dependencies.

The royalty percentage must be configurable.

Support direct and transitive dependencies.

Prevent duplicate payments to the same contribution through multiple paths in the graph.

Design protection against artificial dependency trees, self-citation manipulation, Sybil identities, and manufactured research chains.

Researchers should remain eligible for royalties even after they stop participating as active miners.

Design a separate royalty accounting and settlement layer where native Bittensor emissions cannot support historical recipients directly.

## 9. Measured Model Uplift

The primary economic value of a research contribution is determined by its measurable impact on AI model capabilities.

For each evaluation epoch:

1. Freeze a reference model.
2. Freeze the training configuration.
3. Establish an equal-compute control dataset.
4. Measure model performance on hidden mathematical benchmarks.
5. Train candidate models using submitted research data.
6. Compare results against the equal-compute control.
7. Measure generalization on unseen mathematical problems.
8. Repeat evaluations when necessary to establish statistical confidence.

The evaluation must distinguish genuine research value from generic improvements caused simply by additional training.

Control and experimental models must have comparable token budgets, compute budgets, and training configurations.

## 10. Knowledge Attribution Engine

Implement Data Shapley or a related marginal contribution methodology to estimate the contribution of individual knowledge units.

Define the utility function as the performance of a model trained on a selected subset of knowledge units plus matched control data.

The attribution engine must account for:

- Individual contribution.
- Redundancy.
- Complementary knowledge.
- Interactions between knowledge units.
- Negative contributions.
- Statistical uncertainty.

Start with an exact Shapley implementation for small datasets.

Implement scalable approximations using:

- Monte Carlo permutation sampling.
- Leave-one-out evaluation.
- Gradient-based attribution.
- Influence-based methods.
- Hierarchical attribution.

Use inexpensive methods for preliminary screening and more rigorous evaluations for final reward calculations.

Do not confuse estimated model utility with mathematical proof of scientific importance.

## 11. Benchmark Factory

Build a continuous benchmark generation and evaluation system.

Its responsibility is to measure research utility, not to assign research topics.

The system should:

- Generate new mathematical problems.
- Formally verify benchmark solutions.
- Classify mathematical domains and difficulty levels.
- Maintain hidden evaluation datasets.
- Detect benchmark contamination.
- Rotate evaluation sets.
- Test reasoning generalization.
- Identify weaknesses in existing models.
- Maintain separate final holdout datasets.

Hidden benchmarks must never be accessible to miners or ordinary validators.

## 12. Reward Engine

Reward computation must incorporate:

- Formal correctness eligibility.
- Novelty eligibility.
- Measured marginal model uplift.
- Statistical confidence.
- Verified dependencies for attribution and fraud review, not a score multiplier.
- Historical research royalties.

The primary reward signal should be measurable research utility.

Avoid rewarding raw submission volume.

Reward accounting must be reproducible and deterministic given verified evaluation results.

The total distributed reward must never exceed the allocated reward budget.

## 13. Affine Integration Principles

Study the existing Affine SN120 implementation and its historical evolution before implementing the Bittensor competition layer.

Reuse applicable architectural ideas, including:

- Signed epoch policies.
- Standardized evaluation budgets.
- Controlled submission formats.
- Hidden or independently controlled evaluation sets.
- Model improvement gates.
- Evaluation queues.
- Shared reference models.
- Duplicate detection.
- Statistical verification of improvements.

Do not blindly copy Affine's current incentive mechanism.

Research Factory differs because miners independently choose their research topics, submit scientific knowledge rather than only model improvements, and receive individual knowledge attribution and historical research royalties.

Verify Affine's current documentation and production code before adopting specific implementation details.

## 14. Confidential Computing and Security

Validators must not have direct access to unpublished research content.

Implement the following architecture:

Miner → Encrypted Object Storage → Confidential Worker → Signed Evaluation Receipt → Validator.

The confidential worker performs:

- Research decryption.
- Mathematical verification.
- Novelty verification.
- Dependency verification.
- Model training.
- Benchmark evaluation.
- Knowledge attribution.
- Reward calculation.

Evaluate trusted execution environments and hardware-supported confidential GPU computing.

Use remote attestation to verify that the approved evaluation software is running inside a protected environment before releasing decryption keys.

Validators receive:

- Signed evaluation receipts.
- Cryptographic commitments.
- Attestation evidence.
- Verification results.
- Aggregated utility scores.
- Reward information.

Validators must not receive:

- Plaintext research.
- Private mathematical proofs.
- Training datasets.
- Hidden benchmark questions.
- Decryption keys.
- Unrestricted model checkpoints.
- Logs containing confidential data.

Document the threat model and residual risks.

## 15. Encrypted Storage

Use encrypted, off-chain object storage.

Design an abstraction supporting S3-compatible storage providers and potentially decentralized ciphertext storage.

Requirements:

- Encrypt every research package with an independent data encryption key.
- Use authenticated encryption such as AES-256-GCM.
- Use unique encryption nonces.
- Bind ciphertext to immutable research identifiers.
- Use secure key management.
- Support key rotation and revocation.
- Maintain immutable dataset manifests.
- Use salted plaintext commitments and ciphertext integrity hashes.
- Store only appropriate commitments and metadata on-chain.

Production encryption should take place before untrusted infrastructure receives plaintext.

No ordinary storage administrator or validator should be able to decrypt unpublished research.

## 16. Commercial Dataset Marketplace

The main commercial product is verified scientific data with measurable model improvement.

Potential products include:

- Scientific reasoning datasets.
- Formal proof datasets.
- Mathematics training datasets.
- Specialized post-training datasets.
- Scientific evaluation benchmarks.
- Confidential training services.

Customers may purchase early access to research data during its embargo period.

Prefer controlled confidential training when appropriate.

If customers receive downloadable plaintext, document that redistribution cannot be technically prevented with absolute certainty.

## 17. Periodic Open Data Release

All finalized accepted research datasets must eventually become public.

Each research cohort enters a predefined commercial embargo period, initially proposed as 90 days.

The dataset lifecycle is:

OPEN → CLOSED → FROZEN → EMBARGOED → RELEASE_READY → MANUAL_APPROVAL → PUBLISHED.

Implement a dedicated manual release mechanism.

The release process must:

1. Freeze the complete accepted dataset inventory.
2. Generate a signed release manifest.
3. Verify that the embargo period has expired.
4. Require explicit manual release approval.
5. Require a configurable threshold of independent authorized signatures.
6. Decrypt all data included in the finalized cohort.
7. Verify every plaintext commitment and integrity hash.
8. Publish the complete decrypted dataset publicly.
9. Publish the corresponding metadata, dependency graphs, and licenses.
10. Publish individual authorized object decryption keys and commitment salts if required for independent reconstruction.
11. Record an immutable audit trail.

Never release the master encryption key or keys belonging to unpublished cohorts.

The release mechanism must prevent premature releases, incomplete dataset publication, replay attacks, and unauthorized approvals.

Public release is irreversible.

Raw hidden benchmarks, credentials, unrelated rejected submissions, and security logs are not part of the public research dataset.

## 18. Bittensor Integration

Implement miner and validator software compatible with the current Bittensor SDK.

Validators should derive weights from independently verifiable evaluation results.

Keep confidential computation separate from the Bittensor communication protocol.

Design versioned messages for:

- Research submission commitments.
- Admission receipts.
- Verification receipts.
- Attribution receipts.
- Reward calculations.
- Royalty accruals.
- Dataset freeze manifests.
- Release proposals.
- Release approvals.
- Public dataset releases.

Begin with local execution and simulated subnet participants before deploying to Bittensor testnet.

## 19. Repository and Development Workflow

Create a public GitHub repository named `research-factory`.

The code and protocol should be public, but unpublished research data must remain confidential.

Use the following initial structure:

- `miner/`
- `validator/`
- `verifier/`
- `attribution/`
- `training/`
- `benchmarks/`
- `storage/`
- `confidential_worker/`
- `royalties/`
- `release/`
- `protocol/`
- `tests/`
- `docs/`

Prefer Python for the Bittensor, AI, training, and verification infrastructure. Evaluate suitable languages for security-critical components.

Create:

- README.md
- SPEC.md
- ARCHITECTURE.md
- ROADMAP.md
- SECURITY.md
- THREAT_MODEL.md
- CONTRIBUTING.md
- AGENTS.md
- Automated GitHub Actions tests.

Create GitHub Issues for major milestones and implementation tasks.

Never commit private datasets, credentials, encryption keys, or sensitive logs.

Use small, well-tested Git commits.

## 20. Development Roadmap

### Phase 1 — Protocol Foundation

- Domain models.
- Research submission schemas.
- Knowledge unit identifiers.
- Dependency DAG.
- Reward accounting.
- Encrypted storage abstraction.
- Local protocol simulation.

### Phase 2 — Mathematical Verification

- Lean integration.
- Formal proof checking.
- Axiom verification.
- Automatic dependency extraction.
- Dependency graph validation.
- Duplicate detection.

### Phase 3 — Model Utility

- Reference model training.
- Hidden mathematical evaluations.
- Matched-compute control experiments.
- Data Shapley attribution.
- Statistically rigorous reward signals.

### Phase 4 — Confidential Infrastructure

- Attested confidential workers.
- Confidential GPU training.
- Secure key management.
- Signed evaluation receipts.
- Security isolation and threat-model testing.

### Phase 5 — Dataset Lifecycle

- Commercial dataset versioning.
- Cohort freezing.
- Embargo enforcement.
- Manual threshold-authorized decryption.
- Verified public dataset release.

### Phase 6 — Bittensor Testnet

- Miner implementation.
- Validator implementation.
- Weight calculation.
- Testnet deployment.
- Incentive testing.
- Sybil and manipulation testing.

### Phase 7 — Commercial Infrastructure

- Dataset marketplace.
- Customer access.
- Confidential training API.
- Royalty settlement.
- Production monitoring.

## 21. Instructions for Codex

Act as the lead software architect and engineer of Research Factory.

First, create the repository structure, technical documentation, and development roadmap.

Inspect any existing implementation before replacing code.

Break the project into small, independently testable modules.

Implement Phase 1 and Phase 2 first.

Use test-driven development for critical protocol components.

Do not use mocked evaluation results as evidence of real scientific verification or model improvement.

Clearly distinguish implemented features, experimental features, and proposed features.

Do not mark a task complete until the implementation and its tests have been verified.

Maintain the roadmap and GitHub Issues throughout development.

Prioritize scientific correctness, economic incentive alignment, reproducibility, security, and scalability.

Identify architectural uncertainties and present meaningful design alternatives when major decisions are required.

Begin implementation now.
