# Research Frontier 4 · proof reuse across models

## Design registered before generation

Run three frozen local language models. Use SmolLM2-360M (f8027fd0eaeea54caa13c31d31b9fdc459c38b49), Qwen2.5-Math-1.5B (4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2) and the previous Qwen2.5-Coder-0.5B baseline (8123ea2e9354afb7ffcc6c8641d1b2f5ecf18301). Each model receives the same six historical lemmas. The research miner demonstrates four different derived results. The volume miner specializes a single derived result four times with different constants. All examples must pass Lean with their declared dependencies.

Use twelve paired blocks of four questions each. Each block tests two divisibility results and two binary-string counts. The input variable cycles between n, n + m and n * m. Test the library alone, each miner, both, and eight leave-one-out contexts. Generate one greedy line per prompt with a 32-token ceiling after by. Do not tune on test results. Each checkpoint has 576 attempts. Compare models separately. Report both kernel correctness and the stricter primary metric, a valid proof whose elaborated dependency closure contains the specified earlier lemma and its full ancestry. A bypass proof earns a correctness point only. The chain requirement is a benchmark rule, not a claim that these identities admit no other derivation.

Measure per-unit net gains against the matching deletion with paired quartet sign flips. Adjust across 24 unit-model comparisons with Holm at 0.05. Treat all model and package comparisons as descriptive. Test removal of intermediate history, fabricated edges, shared ancestors, replay and signed settlement. Model a separate hypothetical USD 100 net sale for every chain-qualified solution in each single-miner arm. Each is an independent scenario with 70% creator share and 30% to prior beneficiaries. Pay for each unique formal ancestor only once. Use the verified graph, not prompt mentions. There is no actual sale, royalty entitlement, novelty approval or transfer.

Seed commitment `3dc0b815716bd9be503a6ee1e76899ce6e3f8eae7604c000533e060f9169a20a`.

## Observations

[Open the offline explorer](chains.html) after downloading it. The explorer includes all first-line completions and their direct dependencies. The [raw generations](../results/chains.jsonl), [Lean verdicts](../results/chain-audit.json) and [reconciled results](../results/chain-study.json) are also available separately.

| Frozen checkpoint | Library only | Research | Volume | Both | Research by rule | Volume by rule |
|---|---:|---:|---:|---:|---|---|
| SmolLM2-360M | 1 | 12 | 4 | 12 | 4 / 0 / 4 / 4 | 4 / 0 / 0 / 0 |
| Qwen2.5-Coder-0.5B | 0 | 37 | 9 | 21 | 12 / 12 / 9 / 4 | 9 / 0 / 0 / 0 |
| Qwen2.5-Math-1.5B | 0 | 35 | 24 | 40 | 6 / 6 / 11 / 12 | 12 / 0 / 2 / 10 |

Each arm has 48 goals, 12 each for split, group, pair and triple in that order. All accepted proofs also qualified for chain credit. Among the single-miner arms, research solved 84 of 144 model-goal pairs (58.3%) and volume solved 37 (25.7%). Volume matched research on SmolLM2 divisibility and Math divisibility in aggregate. Its largest deficit was binary-string counting on Coder, with zero successes against 13. The models answered the same questions, so these totals describe 48 distinct goals.

### Affirmation at the example level

The signed effect counts additional solutions minus lost solutions with the example present. Each comparison keeps the other three examples from that miner. Three of the 24 comparisons survived correction.

| Model | Unit | Added | Lost | Net | Adjusted p |
|---|---|---:|---:|---:|---:|
| Coder | u0 · split | 13 | 2 | +11 | 0.04297 |
| Coder | u3 · triple | 28 | 0 | +28 | 0.01172 |
| Math | u3 · triple | 20 | 0 | +20 | 0.01172 |

A deletion changes prompt length and position. Even a single example can affect unrelated rules. These conditional effects overlap and cannot be summed into a payout. No volume example passed the corrected threshold. A null result does not establish zero influence. The sign-flip test enumerates all 4,096 assignments under block sign symmetry. Shared templates may correlate blocks. Results are exploratory outside this task generator.

### Citation and settlement

A grouped divisibility solution uses group → split → factor. A three-step count uses triple → pair → bit and triple → bit. The latter pays Dina once for bit. With three distinct ancestors, each receives $10. With two, each receives $15. A missing intermediate fails verification. Claims in a miner declaration cannot substitute for references in the elaborated proof.

The 121 separate order simulations produced $12,100 net, $8,470 in creator credits and $3,630 in historical credits. All 121 duplicate submissions failed. The ledger was reopened before balances were reconciled. Each scenario credits its context miner as the hypothetical solution creator. The experiment does not assign the creator share to individual prompt examples or aggregate competing solutions as one real sale.

### Scope

The genius and scammer are scripted submission strategies. All eight demonstrations are correct. The research miner has broader coverage by design. Token totals for research and volume were 25,816 and 23,944 on SmolLM2 and 23,352 and 21,576 on each Qwen model. Order, length and coverage are potential confounders. The models are frozen and the constants are held out from demonstrations. These are new instances of familiar identities. Neither scientific novelty nor absence from pretraining has been established.

## Reproduction

From the repository root, install the base requirements and provision the pinned Lean toolchain and Mathlib cache as in the main README. To rerun the checks on the released fixtures without model weights, use a fresh directory.

```sh
trial=$(mktemp -d)
python -m frontier.chain_audit < results/chains.jsonl > "$trial/audit.json"
diff -u results/chain-audit.json "$trial/audit.json"
python -m frontier.chain_report > "$trial/report.json"
diff -u results/chain-study.json "$trial/report.json"
python -m frontier.chain_explorer
python -m pytest -q tests/test_lineage.py
```

The report reads the published audit. For an offline installation, RF_LEAN_BINARY can point to the absolute path of the pinned Lean binary with the local project dependencies already built.

For generation, use a separate Apple Silicon environment with mlx 0.33.0, mlx-metal 0.33.0, mlx-lm 0.32.2, transformers 5.27.1, tokenizers 0.23.3 and safetensors 0.8.0. Under MODELS, place HuggingFaceTB/SmolLM2-360M in SmolLM2-360M, Qwen/Qwen2.5-Coder-0.5B in qwen and Qwen/Qwen2.5-Math-1.5B in Qwen2.5-Math-1.5B. Use the revisions above with model.safetensors, config.json, generation_config.json, tokenizer_config.json and tokenizer.json. Weights are excluded from the release.

```sh
trial=$(mktemp -d)
printf '%s' fce75eed3e2ac4672b9dfc117d32abbd > "$trial/seed"
for model in smol coder math
do
  python chain_study.py "$MODELS" "$trial/seed" "$model" "$trial/$model.jsonl"
done
cat "$trial/smol.jsonl" "$trial/coder.jsonl" "$trial/math.jsonl" > "$trial/rows.jsonl"
```

The runner resumes complete contexts, caches the shared prefix and decodes batches of 12. The output token counts include generation after the first line up to the stop or cap. Only the first line enters verification. Numerical differences across hardware may change greedy output. Return to the base environment to audit new rows. Use a separate checkout for replacing fixtures and generating a new report.
