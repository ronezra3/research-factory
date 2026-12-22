# What each unit contributed

Run `python citation_study.py` for the disposable three-epoch example. Inspect the [public fixture](../results/citation-study.json) or download the [Hebrew calculator](citations.he.html). Only synthetic fixtures may be published. Real graphs, benchmark inputs, identities, measurements and accruals belong inside the private worker.

## Three different questions

1. How much did each new training example help? For each of eight initialization seeds, fit all four choices of two new examples or their matched controls. The model fits two coefficients for arithmetic. Utility is the reduction in held-out mean squared error in millionths. Average each example's marginal effect over inclusion orders. Report the effect alone, removal from the full set, interaction at the empty baseline and standard error across seeds. The sum of Shapley values must equal full utility minus control exactly.
2. How much depends on each historical proof? Replay the same utility tables across all subsets of the two new and two historical units. A training example is available only if its complete recorded Lean proof chain is present. Missing examples revert to their controls. These 128 lookups reuse 32 fits. This second Shapley decomposition assigns the same total gain across four units. Never add the two decompositions together. It assumes fixed proofs and no alternative derivation. It cannot measure intellectual inspiration or the result of independently training on a historical theorem. Exact enumeration supports up to eight players per game.
3. What accrues on an authorized sale? The private worker weights new units by positive Shapley remaining after a two-standard-error deduction, with a 5% relative bonus for matching declared dependencies. This heuristic has no calibrated guarantee. The issuer signs gross and documented costs in minor units, currency, unique order, assessment digest and policy rate. The worker binds the split to that digest and rate. The local book checks both signatures and rejects repeat orders. The example bypasses production novelty and licensing review for a synthetic sale only.

By default 30% of each eligible unit's share goes equally to distinct previous beneficiaries across direct and transitive dependencies. The creator retains the rest, or all if there is no other beneficiary. Repeated paths count once at shortest distance. A beneficiary's share is itemized across their cited units. Unassigned minor units stay in reserve. With no eligible unit all profit stays in reserve. Prior owners need no active miner slot. Identity grouping requires trusted owner data. Undisclosed aliases and unnecessary but valid dependencies remain review risks. No transfers occur.

## Language models

Run `python impact_report.py` to replay all four matched arms of the first GRU and Transformer experiments and check the original per-seed values. The two players here are changes to the training representation for addition and multiplication. All four paired 95% intervals include zero. See [measured effects](../results/language-impact.json). Exact arithmetic on the observed utility table does not eliminate sampling uncertainty.

## Beneficiary identity

The v2 sale assessment requires an authority-signed, epoch-specific alias snapshot. The worker first checks submissions against their original miner identities, then resolves the graph to beneficiaries before splitting profit. It binds the authority and snapshot hashes into the assessment. The authority must be configured independently of the submitting miner. The local fixture creates a disposable signing key. Deployment needs a trusted registry and a single published snapshot commitment for each epoch.
