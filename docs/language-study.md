# Frozen local proof-completion experiment

Protocol rf.proof-lm.v1 uses seed 61027 for a fresh public synthetic split, after a GRU smoke test on seed 37. No external datasets or model weights are used. Lean must verify all 360 references. Use two-digit natural numbers, variables n or m and commutativity of addition and multiplication. For each number include both orientations and operators. Disjoint number sets comprise 24 reference, 24 adaptation, 12 development and 30 test values. No adaptation after test scoring.

Each architecture starts from its own reference checkpoint (seed 1729, 200 steps). Restore identical weights and reset AdamW for each subset. Run 80 steps with 16 sequences and 15 next-token targets per sequence. Control uses the number first. Candidate uses the variable first. Switch one operator at a time for exact two-player Shapley. Both arms see the same identities in different orientations. These are training representations, not novel theorems.

The primary endpoint is greedy exact match of all five proof tokens including the end marker on 120 held-out statements. Report candidate minus control in percentage points. The 95% paired t interval across eight minibatch seeds measures optimizer-order variability conditional on one fixed reference and split. It cannot quantify uncertainty across mathematical domains. Alternative valid proof strings may score zero. The synthetic split is public and must never determine live rewards.

## Independent follow-up

Protocol rf.proof-lm.v2 tests the exploratory orientation effect on 720 distinct three-digit values from shuffled seed 90217. Each of eight disjoint blocks uses a new Transformer reference and a different initialization seed (110 through 117). Compare a balanced mix within each operation and variable against the average of forward-only and reverse-only training. The balanced condition switches orientation every two values. Each arm uses 23,040 next-token targets and 120 unseen examples, with six proof tokens. Confirm the effect only if the paired two-sided 95% t interval over the eight block differences excludes zero in the predicted direction. All other settings match the original experiment.
