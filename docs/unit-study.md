# Individual proof examples, protocol rf.proof-lm.v5

Before running the experiment we fix four players in order. Each replaces the matched control in one adaptation slot. The numerals are the first eight elements of the shuffle below, in consecutive candidate/control pairs. Slots use addition forward, addition reversed, multiplication forward and multiplication reversed, with variables n,m,n,m. All other rows and token counts are identical across arms.

Exclude the 640 v3/v4 numbers from 1000 through 9999 and shuffle the rest with Python Random(521406). After eight fixed numbers take 16 consecutive disjoint blocks of 68 numbers. Each block has 24 warmup numbers (96 rows), 12 common adaptation examples and 32 unseen test numbers (128 prompts). Certify all targets in Lean. No model selection or early stopping. Train one GRU and one Transformer per block with seed 8500 + block and 200 warmup steps. Restore the same checkpoint before each of 16 subsets. Run AdamW at 0.006 on the full 16-row batch for 16 steps. No random row omission.

Primary endpoint is exact greedy proof accuracy in percentage points. Use exact Data Shapley over the observed 16-arm table, paired by block. Report mean and standard error across 16 blocks, paired t intervals and approximate simultaneous 95% intervals using Bonferroni over four players and two architectures (15 df, critical value rounded up to 3.177105). Blocks vary initialization, context and evaluation set together. Prompts within blocks are not independent replicates. Secondary descriptive endpoint is reduction in teacher-forced proof loss in nats per token rounded to millionths before attribution. Report uncertainty, leave-one-out, standalone effect and pair interactions on the empty background. These fixed examples represent familiar theorem specializations. Effects are relative to specific replacements. Do not issue rewards.

## Independent follow-up rf.proof-lm.v6

After observing the v5 GRU floor and the wide Transformer intervals, fix one further 16-block Transformer study. Retain the four candidate examples. For each block use four distinct controls and 68 new context and test numbers, all from the unused tail of the v5 shuffle starting at offset 1096. Use fresh seed 8516 + block. Preserve all training budgets, score definitions and the conservative v5 interval width multiplier. Do not pool with v5 or select successful examples after seeing the results. These effects now average over different matched replacements. The GRU is excluded from this follow-up because v5 full and control accuracy were both zero.

## Measured results

| Study | Control correct / 2048 | All four / 2048 | Difference in points | Descriptive paired 95% interval |
|---|---:|---:|---:|---:|
| v5 Transformer | 208 | 214 | +0.293 | −1.562 to +2.148 |
| v6 Transformer | 128 | 145 | +0.830 | −0.724 to +2.384 |
| v5 GRU | 0 | 0 | 0 | Floor, no useful estimate |

Each test prompt contributes to every arm in its block. The joint contrast is the mean of the 16 block differences, with half-width 2.13145 times their sample standard deviation divided by four. The table below shows individual Transformer contributions in percentage points with simultaneous intervals within each experiment.

| Fixed prompt | v5 effect [interval] | v6 effect [interval] |
|---|---:|---:|
| n + 2812 | +0.090 [−1.533, +1.712] | +0.045 [−1.255, +1.345] |
| 7906 + m | +0.220 [−1.117, +1.556] | +0.639 [−0.845, +2.123] |
| n * 6591 | +0.228 [−1.509, +1.965] | −0.167 [−1.271, +0.938] |
| 4085 * m | −0.244 [−1.566, +1.077] | +0.313 [−0.441, +1.067] |

Neither experiment establishes an individual gain. Both multiplication estimates change sign. The context, initialization and controls vary together across studies. Scoring exact reference text misses alternative valid proofs. GRU accuracy barely varied across subsets, even though target token probabilities changed. The secondary loss results are exploratory. Using the v5 reference and control performance to select the v6 architecture limits inference to that follow-up design.

## Reproduction

Run from the repository root in the local Lean environment. Use only the public synthetic fixtures here.

```sh
python unit_study.py > /tmp/rf-v5.jsonl
python unit_report.py < /tmp/rf-v5.jsonl > /tmp/rf-v5.json
python replication.py > /tmp/rf-v6.json
```

See the [v5 measurements](../results/proof-lm-v5.json), [v6 measurements](../results/proof-lm-v6.json) and [offline Hebrew report](unit-impact.he.html). Across both runs, 32 blocks each checked 244 target instances in Lean with repeated examples counted, and 768 adaptation runs each trained on 5,376 next-token targets. Reproducibility of floating-point training depends on the platform. The exact rational decomposition is reproducible from the saved scores.

## Separate private simulation

The individual worker accepts a signed submission through Inbox, in the four slot order above. It checks four-digit commutativity examples with exact proof and training text. An operator secret and policy determine two fixed private blocks and controls. Overlap causes rejection. The worker returns a private per-UID breakdown in correct-answer counts summed over both blocks. Only the signed aggregate Screen goes to a validator. Its commitment covers the private trials and breakdown. This short screen has no uncertainty gate, cannot authorize rewards, and must not be published with its private return value. The local process has no hardware isolation.
