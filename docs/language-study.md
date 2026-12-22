# Frozen local proof-completion experiment

Protocol rf.proof-lm.v1 uses seed 61027 for a fresh public synthetic split, after a GRU smoke test on seed 37. No external datasets or model weights are used. Lean must verify all 360 references. Use two-digit natural numbers, variables n or m and commutativity of addition and multiplication. For each number include both orientations and operators. Disjoint number sets comprise 24 reference, 24 adaptation, 12 development and 30 test values. No adaptation after test scoring.

Each architecture starts from its own reference checkpoint (seed 1729, 200 steps). Restore identical weights and reset AdamW for each subset. Run 80 steps with 16 sequences and 15 next-token targets per sequence. Control uses the number first. Candidate uses the variable first. Switch one operator at a time for exact two-player Shapley. Both arms see the same identities in different orientations. These are training representations, not novel theorems.

The primary endpoint is greedy exact match of all five proof tokens including the end marker on 120 held-out statements. Report candidate minus control in percentage points. The 95% paired t interval across eight minibatch seeds measures optimizer-order variability conditional on one fixed reference and split. It cannot quantify uncertainty across mathematical domains. Alternative valid proof strings may score zero. The synthetic split is public and must never determine live rewards.

## Independent follow-up

Protocol rf.proof-lm.v2 tests the exploratory orientation effect on 720 distinct three-digit values from shuffled seed 90217. Each of eight disjoint blocks uses a new Transformer reference and a different initialization seed (110 through 117). Compare a balanced mix within each operation and variable against the average of forward-only and reverse-only training. The balanced condition switches orientation every two values. Each arm uses 23,040 next-token targets and 120 unseen examples, with six proof tokens. Confirm the effect only if the paired two-sided 95% t interval over the eight block differences excludes zero in the predicted direction. All other settings match the original experiment.

## Observed results

The [two-digit record](../results/proof-lm-v1.json) contains model hashes, exact-match counts, negative log likelihoods and exact Shapley values. The GRU has 20,756 parameters and the Transformer has 41,492. All runs used one CPU thread and PyTorch 2.11.0. Results below are percentages of complete reference proofs matched.

| Model | Number first | Switch addition only | Switch multiplication only | Variable first | Paired difference, percentage points |
|---|---:|---:|---:|---:|---:|
| GRU | 0.83 | 2.08 | 1.46 | 1.25 | +0.42 [−0.42, 1.25] |
| Transformer | 51.98 | 85.21 | 82.60 | 48.33 | −3.65 [−8.37, 1.08] |

The primary comparison had no clear winner. The high intermediate scores motivated a separate experiment. The [three-digit record](../results/proof-lm-v2.json) contains 8 independently initialized blocks. The balanced condition matched 451 of 960 targets (46.98%). The forward-only condition matched 380 (39.58%) and the reverse-only condition matched 332 (34.58%). The paired gain against the mean of the two single-orientation conditions was 9.90 percentage points [4.58, 15.21]. The balanced arm exceeded the mean control in all eight blocks.

These data support a narrow finding about the order of arguments in two proof templates. Each architecture predicts digits, operation-specific theorem tokens and argument order. Reusing the same theorem schema across splits is intentional. This tests within-template transfer only. The kernel checks target proofs, and scoring compares generated tokens with those targets. An unmatched generation is not necessarily mathematically false. No reference or generation establishes novelty or a commercial reward.

## Reproduction

Run from the repository root with the pinned environment. Use fresh output paths outside the repository. The recorded seeds are for public fixtures only.

```sh
python language_study.py > /tmp/rf-first.json
python confirmation.py > /tmp/rf-second.json
```

The integration test in tests/test_lm_worker.py runs a separate signed class. A private epoch seed determines its number split. The worker checks the submitted templates, each reference proof and each instantiated application in Lean. For exact integer accounting it encodes counts and two-player marginals in half-example units summed across four paired runs. The standard error is in thousandths of a correct answer per run. The receipt exposes no raw proof. This class always withholds rewards.

## Position transfer test

Protocol rf.proof-lm.v3 uses Nat.add_assoc with one four-digit numeral and two variables. Eight disjoint 80-number blocks use shuffle seed 301727. For each block train one Transformer reference on 24 numbers over 200 steps. Adapt on 24 more numbers for 80 steps in each of three arms. Fix 35,840 next-token targets per arm. Compare alternating first and last numeral positions against the mean of the first-only and last-only controls. Alternate by number and hold variable order frequencies fixed.

The primary endpoint is complete greedy proof match for 32 prompts per block with the numeral in the middle, a position never present in fitting. The secondary endpoint uses 64 prompts per block in the two familiar positions. No number overlaps the splits. Use two-sided paired t intervals over eight block differences. A zero-variance difference does not establish equivalence. This is a new task and has no direct accuracy comparison to the two earlier studies. Run `python transfer_study.py` on CPU.

## Targeted adaptation diagnostic

The v3 primary score was zero across all arms. As a post-hoc diagnostic, v4 replaces 16 of 48 balanced adaptation rows per block with middle-position examples for the same training numbers. Retain all eight original splits, verify the 128 additional targets in Lean, and require identical frozen reference digests and exact reproduction of each balanced control. Compare middle-position completion as the primary diagnostic and report changes in both familiar positions. This reuses an inspected test split and cannot confirm a general improvement. Run `python targeted_study.py` in the same CPU environment.

## Position test results

In [v3](../results/proof-lm-v3.json) every arm scored 0/256 on the unseen middle position. On familiar positions the balanced arm scored 25.00%, first-only 23.44% and last-only 20.90%. The paired advantage over their mean was 2.83 percentage points (95% interval −5.00 to 10.66).

In [v4](../results/proof-lm-v4.json) targeted exposure produced 6/256 middle completions, a change of 2.34 points (−0.70 to 5.39). Familiar accuracy fell to 10.94%, a change of −14.06 points (−26.44 to −1.69). These results show a cost on familiar prompts and leave the gain on the target uncertain. The diagnostic reused the earlier test set.
