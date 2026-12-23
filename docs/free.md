# Research Frontier 2 · free term generation

Freeze the same Qwen2.5-Coder-0.5B checkpoint as the first contest. This experiment measures in-context learning from complete submissions. No answer choices, reference proof fragments for the test goal, generated argument filling, reranking or repair. Two identical formatting exemplars precede each context. Generate the first line after the Lean declaration greedily, up to 48 new tokens per problem. Accept proof terms in the local restricted verifier language, also allowing a leading single-line by exact. Unsupported tactics, unsafe terms and failed checks score zero. Infrastructure failures abort scoring.

Keep the same four composite, four repetitive and four diverse control examples. Use 24 fresh literals on six blocks of four rules. Blocks use direct goals twice, composite substitutions twice, conjunction once and a lifted equation or inequality once. Each submission receives the same problem and generation budget. Report actual input lengths separately. Evaluate base, research, volume, joint, diverse and eight leave-one-out contexts. Removing an example preserves the order of the others. For each unit count gains minus regressions versus its own package without that example. These conditional effects can overlap. Do not sum them to infer package gains.

Reward policy for this class requires a positive net package gain. Limit the sum of credited marginal weights per package to the package gain. Discount uncertainty across six paired blocks and retain the proof, novelty, citation and budget gates. No claim of novelty and no actual payment from a synthetic experiment.

Seed commitment `7fb98b779e32a2f002e7d5929763657ad682ab8e167567f0d4d2186a69ed08ea`.

## Reproduction

Use the local model directory, dependencies and Lean setup in [the earlier experiment](frontier.md). CPU inference uses float32 and four threads. This is a different task and the earlier multiple-choice scores cannot serve as a baseline. To reproduce this public fixture from the repository root, set MODEL to the pinned local model directory.

```sh
export HF_HUB_OFFLINE=1
python -c 'import json; print(json.load(open("results/free.json"))["seed"])' > /tmp/rf-free-seed
python -m frontier.free "$MODEL" /tmp/rf-free-seed > /tmp/rf-terms.jsonl
python -m frontier.free_report /tmp/rf-free-seed < results/free-terms.jsonl > /tmp/rf-replay.json
# Compare the frozen v1 result with v2 replay; only the scoring protocol label changes.
python -c 'import json; d=json.load(open("results/free.json")); d["protocol"]="rf.free.net.v2"; assert d == json.load(open("/tmp/rf-replay.json"))'
```

The last two commands check the published generations with Lean without loading model weights. To assess new generations use the new JSONL file instead. The prompt is a Lean file fragment ending at the assignment token. Output is decoded until newline, end token or the generation limit. The parser accepts a single term or strips an initial by exact. It rejects cross-candidate references. Batch screening excludes rejected declarations and any transitive axiom use. The ordinary isolated checker rechecks all surviving terms. The withheld goal proof is used only to check the benchmark itself. The scorer never compares output text to a reference answer. An unsupported tactic can fail even if it would work in a different Lean environment.

The test is deliberately small. Six blocks vary the mathematical form. Per-block observations share a model, demonstration order and templates. The two-standard-error deduction is a conservative scoring heuristic, not a calibrated significance test. For each unit the signed worker records the package mask and the mask after deleting just that demonstration. Score one for a newly correct proof and subtract one for a lost proof. The package is compared against the two formatting examples alone. Zero or negative net effect gives zero weight. Positive values are reduced by twice the block standard error, rounded conservatively to millionths. Utility weights are proportionally capped at the package's discounted net gain without a graph-match multiplier. The graph remains relevant for verified historical royalties and audit. Only independently approved novel and verified contributions qualify. Existing historical shares and unspent integer reserves apply. No negative balance is created.

The signed message binds policy, outcomes, owners, graph and total budget. A local ephemeral key tests verification. The worker is trusted to supply complete masks for one common question order. A production service would need to bind the actual model, benchmark and submitted inventory commitments through an attested worker. This protocol is specific to the free-proof contest. Prior signed evidence versions keep their original semantics.

## Measured results

| Context | Accepted /24 | Direct /8 | Composite arguments /8 | Conjunction /4 | Lifted /4 | Input tokens |
|---|---:|---:|---:|---:|---:|---:|
| Formatting only | 0 | 0 | 0 | 0 | 0 | 1,925 |
| Research | 6 | 2 | 0 | 0 | 4 | 7,061 |
| Repetitive | 2 | 2 | 0 | 0 | 0 | 4,805 |
| Both | 6 | 2 | 0 | 0 | 4 | 9,941 |
| Diverse elementary | 8 | 8 | 0 | 0 | 0 | 5,237 |

The two miners solved disjoint sets. The composite submission solved all four goals shaped like its own demonstrations. Neither package solved any goal with a substituted sum or a logical conjunction. The control covered the direct questions best. No general discovery claim follows. Generation cost varied with the prompt and completion lengths even with the same output cap.

Removing the research examples one at a time reduced the total from six to five for every removal. The inequality example enabled three answers and disrupted two. Each other example enabled one without a loss. Removing one repetition at a time preserved both solutions. Redundant demonstrations can have zero leave-one-out score despite a positive group result. These conditional scores do not allocate all group value like Shapley.

All lower weights reached zero after the uncertainty deduction. Novelty remained unreviewed independently. All 10,000 hypothetical budget units were retained. The signed test in tests/test_net.py separately exercises eligible gains, repeated credit caps, negative effects and historical shares.

Inspect the [individual completions](free.he.html), [raw terms](../results/free-terms.jsonl) and [net measurements](../results/free.json). The preliminary screen may retain declarations that Lean also diagnoses as errors. Isolate rejected batches and count a proof only after a clean independent audit. No retries of generation were allowed.
