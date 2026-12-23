# Protocol v1
The local wire representation is compact sorted-key UTF-8 JSON with integer budgets. Hash domains and signature contexts are versioned. Keep confidential unit identifiers inside the worker. Public commitments require salts.

## Admission and identity

Package v1 contains miner, epoch, license, author and a tuple of units. Each unit includes a unique local name, statement, proof, training text, formal dependency names and optional inspiration. Unit IDs hash the full canonical unit with a domain prefix. Local aliases are scoped to a registry. Changing an alias changes its ID. Do not publish these unsalted fingerprints.

An Ed25519 authority signs the epoch policy. The default token budget uses a byte tokenizer, one token per UTF-8 byte. Replace it with a pinned model tokenizer before training. The CPU pilot uses the training step count and at most eight benchmark examples per fit. The basic demo queue enforces one package per claimed miner and rejects exact unit replays. Failed proofs consume admission. The local caller is trusted to supply authenticated names. Queue state and wrapped object keys disappear on restart.

## Verification

Only trusted code generates Lean commands. A restricted grammar produces a theorem with its submitted proposition as its explicit type. The kernel checks the proof. The audit walks transitive axioms and collects direct constants from the elaborated proof. Registry comparison uses pretty-printed elaborated types and structural equality against imported theorem types. Record a mismatched declaration as audit metadata; use the actual verified proof graph for attribution, not for a score multiplier. Signed receipts bind the policy and ciphertext manifest to aggregate counts. The validator needs neither vault access nor the registry.

## Integer accounting

Only positive eligible weights participate. Divide the budget proportionally using floor division. With eligible ancestors, reserve the policy share in basis points and divide it equally by distinct historical author, excluding the creator. This conservative cap reduces chain inflation but can underpay multiple genuine contributions by one author. Without other authors the creator retains the allocation. Rounding dust remains unallocated. The allocator accepts external inputs and is intentionally disconnected from proof-only receipts.

## Durable private pilot

The pilot uses Inbox and DiskVault. A locally pinned enrollment map binds Ed25519 public keys to names. The miner signs a policy digest, a manifest digest and its identity. SQLite serializes quota, replay and capacity checks. Each authenticated miner has ten admission attempts per minute. Unauthenticated traffic still requires edge throttling. The pilot claims a time-limited lease. A later worker may reclaim an expired job. After three expired attempts the next claim moves the job to failed status. A stale completion is rejected. The legacy take method immediately acknowledges its claim. DiskVault requires an external 32-byte wrapping key on restart. Protect both databases, including their backups. SQLite stores sensitive identifiers, manifest metadata and internal duplicate fingerprints.

## Utility and reward experiments

For every subset, replace omitted training rows at their original positions with control rows. Each row has three numeric tokens. Reuse the initial coefficients within each seed, the update order, step budget and evaluation examples. The utility is negative mean squared error in millionths. Report the mean Shapley marginal across eight seeds and the standard error across those seeds. This uncertainty excludes corpus selection and benchmark shift.

A policy-bound worker signature authenticates fixed-point evidence. The experimental lower score subtracts two standard errors and floors negative results at zero. Graph agreement no longer changes positive utility weights. The confidence deduction remains experimental and requires calibration. Reward evidence, epoch verdicts and decisions, and free/tactics settlement signatures use v2 domains; sale assessment uses rf.mse.v3. Earlier signatures must not be reinterpreted under the new scoring rules. Verification receipts retain their existing graph-match counts. Ledger.post records local integer credits once per epoch. Only a trusted coordinator may supply the budget, graph, historical authors and registration snapshot. Never treat a private diagnostic result as a public receipt.
