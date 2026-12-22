# Local verification contract

The trusted renderer imports Lean 4.19.0 and Mathlib.Data.Nat.Basic. Miners supply propositions and proof terms. They may not submit files, imports, declarations, extra commands or executable tactics.

## Examples

| Proposition | Proof |
|---|---|
| `a * (b + c) = a * b + a * c` | `Nat.mul_add a b c` |
| `n ^ (m + 1) = n ^ m * n` | `Nat.pow_succ n m` |
| `a <= b -> a + c <= b + c` | `Nat.add_le_add_right h c` |
| `0 + n = n` | `induct n \| rfl \| congrArg Nat.succ ih` |

Binders follow the order a, b, c, k, m, n, x, y, z. Use h for the optional hypothesis. Induction accepts one base case and one successor term with k and ih. It uses Nat.rec and reserves k. A lexical allowlist permits selected constants and references of the form RF.name. All accepted theorems must pass elaboration and have an empty transitive axiom set. Even library theorems can fail that rule. For example, Nat.pow_two uses propext in the pinned environment. The benchmark uses an imported theorem type comparison, not a search over all mathematical literature.

## Registry and review

Archive reopens immutable encrypted packages by manifest and rewrites RF references to stable IDs derived from a salted manifest and its unit. Submit local names inside one package and use returned IDs to cite past work. The graph is built from the elaborated proof terms. Call review before register for an alternative proof. Library matches, alternate proofs and derived lemma candidates are review labels only. The private journal references the vault, so availability depends on the original objects and keys. The caller must authenticate admission. Registering a proof is not an acceptance decision for public release.

The comparison helper supports sparse multivariate normalization of bounded natural-number polynomials, powers through eight and ordered relations. It preserves relation direction and falls back to a lexical key outside the expansion budget. Checks for impossible hypotheses and vacuous conclusions are incomplete. Never treat similarity as correctness or originality.
