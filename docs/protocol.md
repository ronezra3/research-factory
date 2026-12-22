# Protocol v1
The local wire representation is compact sorted-key UTF-8 JSON with integer budgets. Hash domains and signature contexts are versioned. Keep confidential unit identifiers inside the worker. Public commitments require salts.

## Admission and identity

Package v1 contains miner, epoch, license, author and a tuple of units. Each unit includes a unique local name, statement, proof, training text, formal dependency names and optional inspiration. Unit IDs hash the full canonical unit with a domain prefix. Local aliases are scoped to a registry. Changing an alias changes its ID. Do not publish these unsalted fingerprints.

An Ed25519 authority signs the epoch policy. The default token budget uses a byte tokenizer, one token per UTF-8 byte. Replace it with a pinned model tokenizer before training. Training and benchmark step fields are reservations. The queue enforces one package per claimed miner and rejects exact unit replays. Failed proofs consume admission. The local caller is trusted to supply authenticated names. Queue state and wrapped object keys disappear on restart.

## Verification

Only trusted code generates Lean commands. A restricted grammar produces a theorem with its submitted proposition as its explicit type. The kernel checks the proof. The audit walks transitive axioms and collects direct constants from the elaborated proof. Registry comparison uses pretty-printed elaborated types and structural equality against imported theorem types. A mismatched valid graph loses its bonus. Signed receipts bind the policy and ciphertext manifest to aggregate counts. The validator needs neither vault access nor the registry.

## Integer accounting

Only positive eligible weights participate. Divide the budget proportionally using floor division. With eligible ancestors, reserve the policy share in basis points and divide it equally by distinct historical author, excluding the creator. This conservative cap reduces chain inflation but can underpay multiple genuine contributions by one author. Without other authors the creator retains the allocation. Rounding dust remains unallocated. The allocator accepts external inputs and is intentionally disconnected from proof-only receipts.
