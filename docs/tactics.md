# Research Frontier 3 · registered design

Freeze Qwen2.5-Coder-0.5B at the local checkpoint used for Frontier 2. Keep the 12 submitted statements. Express their proofs as tactic demonstrations. Use the same 13 contexts and order, including two common formatting examples. Give only the declaration through the by keyword. Greedily generate one line of tactics with a 32-token cap and no repair. Unknown tactics count as failures. Check submitted and reference proofs in the isolated Lean environment.

Draw 192 distinct unused three-digit literals relative to Frontier 2. Use 48 paired blocks, four goals each (commutation, distribution, powers, order). Cycle through four strata with 12 blocks each. Lift the core relation through an outer addition, substitute a composite expression then lift, combine the core with a second proposition, or lift twice. Vary the outer operands and contexts. Share all questions across arms. Do not stop on significance, add prompts or select a best seed. One fixed model and demonstration order limit inference to this task distribution.

Primary family of eight tests compares each full miner package against the same ordered package with one unit removed. Within each block compute gains minus losses. Perform two-sided exact paired sign-flip tests of the block totals under sign exchangeability, using the eight-test Holm correction at 0.05. Report absolute counts, percentage points, descriptive paired t intervals across blocks (47 df) and nonzero block counts. At least nine nonzero equal-sized blocks in one direction are needed to pass the strictest Holm threshold. There is no guaranteed power for rare effects. Treat strata, package comparisons and quality-control arms as descriptive. Keep novelty review and no live payments. Any public test set is retired after use.

Seed SHA-256 commitment `881b4720f196d4b61eb8ebffbdba5010db48831cafd0115a9738a8f9c2945ee7`.

## Implementation and replay

Use the [pinned Qwen weights and optional dependencies](frontier.md) from the local inference environment. Training is not required. The original run used float16 on Apple Metal, with 48 prompts per batch. The model receives cached common prefix tokens and a left-padded question ending in `:= by`. Generation ends at newline, end-of-text or 32 tokens. Each output includes the fixed by prefix. Common examples, answer order and checkpoint remain fixed. Input lengths vary. A CPU float32 fallback may change decoded answers.

```sh
export HF_HUB_OFFLINE=1
python -c 'import json;print(json.load(open("results/tactics.json"))["seed"])' > /tmp/rf-tactics-seed
python tactic_study.py "$MODEL" /tmp/rf-tactics-seed /tmp/rf-tactics.jsonl
python -m frontier.tactic_report < results/tactics.jsonl > /tmp/rf-tactics-audit.json
diff results/tactics.json /tmp/rf-tactics-audit.json
```

Use a fresh output path for new generations. The runner resumes a partial JSONL file at complete batch boundaries. Use the last two commands to reproduce the archived scores with Lean alone. The public dataset must be retired for future experiments. The score checks generated code against its statement, independent of reference text. Identical statement and answer pairs are verified once and reused across arms. All 52 batches must be present exactly once. A correct answer in a different arm cannot fill a missing prediction.

The signed reward class rf.tactics.holm.v2 accepts two four-unit packages from distinct beneficiaries. Each package must beat the baseline after two block standard errors. Each individual weight requires verified correctness, reviewed novelty, a positive discounted removal effect and Holm-adjusted p at most 0.05. Package caps still apply; dependency declaration agreement does not alter scores. The signed aggregate is a local simulation. The benchmark contains known mathematics and has no approved novelty. Negative effects cannot earn rewards. Actual payments are disabled.

## Measurements

The local run completed 2,496 attempts. The model generated 2,065 scripts beginning with rw and 431 beginning with apply. Of 987 distinct question-script pairs, 728 passed the syntax filter and were eligible for elaboration. Identical pairs share the same verdict. The following counts include all attempts, including syntax failures.

| Context | Accepted /192 | Lifted /48 | Composite /48 | Conjunction /48 | Twice lifted /48 | Input tokens |
|---|---:|---:|---:|---:|---:|---:|
| Formatting only | 0 | 0 | 0 | 0 | 0 | 18,012 |
| Research | 92 | 45 | 12 | 0 | 35 | 53,148 |
| Repetitive | 5 | 0 | 5 | 0 | 0 | 43,356 |
| Joint | 95 | 48 | 12 | 0 | 35 | 78,492 |
| Diverse elementary | 36 | 24 | 8 | 0 | 4 | 45,852 |

Research exceeded repetitive by 87 accepted proofs, or 45.31 percentage points. Their successes were disjoint. Across the 48 blocks, research won 31, tied 17 and lost none. The larger input budget consumed by research is a confound. The joint context reached 95 correct despite no individually significant repetition. Conditional effects inside one package need not predict its contribution in a different context.

| Removed unit | Gained with unit | Lost with unit | Net | Net percentage points [descriptive 95% interval] | Holm p |
|---|---:|---:|---:|---|---:|
| Research, commutation | 20 | 0 | +20 | 10.42 [6.80, 14.03] | 0.00001335 |
| Research, distribution | 20 | 1 | +19 | 9.90 [6.01, 13.78] | 0.00004578 |
| Research, powers | 28 | 2 | +26 | 13.54 [8.82, 18.27] | 0.00000381 |
| Research, order | 24 | 5 | +19 | 9.90 [6.01, 13.78] | 0.00010490 |
| Repetition 1 | 0 | 1 | −1 | −0.52 [−1.57, 0.53] | 1 |
| Repetitions 2, 3 and 4, each | 0 | 0 | 0 | 0 [0, 0] | 1 |

The primary findings concern these prompts and this checkpoint. Demonstration removal changes prompt length and position as well as content. The test assumes independently sign-exchangeable block effects under the null. Changing numerals within shared templates is weak evidence for transfer to independent fields. In particular 80 of 92 research successes came from the two lifting families. No context solved a conjunction. A zero-width empirical interval on tied observations cannot establish equivalence. There is no approved novelty or payment. Avoid comparing percentages directly with the earlier free-term trial, which used other goals, demonstrations, hardware precision and generation length.

[Interactive Hebrew explorer](tactics.he.html) · [Computed metrics](../results/tactics.json) · [Generated scripts](../results/tactics.jsonl)
