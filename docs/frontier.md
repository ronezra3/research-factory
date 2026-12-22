# Research Frontier, local protocol 1

This plan replaces the unrun v7 training proposal at the user's request. Freeze Qwen2.5-Coder-0.5B (8123ea2e9354afb7ffcc6c8641d1b2f5ecf18301). Before looking at any results, define two simulated submissions of four correct proofs each. One combines four different rules with new contexts. The volume strategy specializes commutativity four times. An additional control specializes four different rules once each. These are authored strategies. Neither representativeness nor mathematical originality is assumed.

Freeze the submitted proofs before drawing the benchmark seed. Generate 16 disjoint blocks of 12 queries. Each has one problem per rule and difficulty. Test unseen literals, new composite substitutions and transfer into conjunction. Never include problems from these blocks during adaptation. Score all questions including those already solved. The frontier is the subset missed by the untouched model. Measure gained, lost, net, retained, gain per 1,000 real input tokens and per fixed step budget. Measure downstream capacity via a separate verified extension of each first-level solution. These extensions are conditional reuse, not observations of later research.

The model sees only the goal and the same four-rule menu. It ranks one rule. A deterministic renderer supplies argument instantiation and structural scaffolding. The successful action must recover the exact reference rule and the corresponding complete reference proof must pass Lean. No free-form theorem discovery is claimed. Use a rank-2 LoRA update restricted to four vocabulary output rows, 16 full-batch Adam steps at 0.01 with seed 173, normalized final hidden features (unit RMS), zero initial up projection. All coalitions use the same eight slots, masked for absent units. Compare the untouched model, either submission, both and the diverse simple control. Evaluate all 256 subsets of the main eight examples to calculate exact Shapley. Use paired block t intervals (15 df) for the primary difference in solve rate and descriptive per-unit effects. Blocks vary goals, not training seeds or miners. Do not award tokens. Check overlap and library specializations, never infer world novelty.

Evaluation seed commitment (SHA-256 over hex text) `c6aa668c113f44b3736f852f36e5cb70c5f35f93be4a0073ef569fc1205f0fd9`.

## Planned sensitivity check after the first run

The untouched model scored only on the fourth rule. Repeat on 192 disjoint literals, cycling through all four menu rotations for each goal and submission. For each menu train with seeds 173, 274, 375 and 476. Reuse frozen model features within each rotation. Score the same five arms as before. Average the 16 paired views of each question before comparing blocks, never count them as independent goals. Report per-menu differences and sensitivity to initialization. No new miner examples. This diagnostic was chosen after inspecting the first experiment.

Second seed commitment `af9438c1894f0fd24500aef55105ee4ec6ad1c39dfa82697026fbcf4ab23ec4a`.

## Results and interpretation

All twelve submitted proofs passed the Lean kernel and the zero-axiom check. The library screen matched all four narrow and all four diverse elementary submissions, versus zero of the composite submissions. The latter are simple consequences of known results. Absence of a match is not evidence for scientific novelty. There were no exact submission statements in the held-out tasks.

| Package | First correct /192 | Gains | Losses | Net per 1,000 prompt tokens | Repeat mean /192 |
|---|---:|---:|---:|---:|---:|
| Unadapted | 48 | 0 | 0 | — | 48 |
| Composite | 64 | 32 | 16 | 64.00 | 60.375 |
| Repeated | 48 | 48 | 48 | 0 | 48 |
| Both | 48 | 48 | 48 | 0 | 48 |
| Diverse elementary | 80 | 48 | 16 | 147.47 | 70.3125 |

The first composite-minus-repeated contrast was +8.33 percentage points [4.71, 11.96]. With rotating menus, the mean contrast was +6.45 [5.55, 7.35]. The latter interval uses variation across literal blocks after averaging the 16 settings per question. It omits uncertainty over model choice, initialization and problem families. Composite won nine settings, tied four and lost three. Its scores ranged from 35 to 88, so the narrow block interval is a poor summary of deployment risk. Diverse elementary exceeded composite by 5.18 points on average in the repeat. No grade was assigned from the labels of the miners.

In the repeat the composite package averaged 22.50/64 on simple substitutions, 20.69/64 on composite expressions and 17.19/64 on conjunctions. Repeated scored 16/64 at each level. The first run unlocked 33, 16 and 32 conditional extensions for composite, repeated and diverse respectively. These count only verified descendants with their prerequisite solved. No claim about future revenue, intellectual ancestry or actual scientific impact follows.

The joint package erased the first composite gain. The full eight-player decomposition sums to zero. The powers example had the highest Shapley value (+3.989 solution equivalents). Scores are relative to all coalitions and depend on this solver. Zero standalone gains coexist with positive and negative marginal effects in combination.

## Scope and reproduction

These are simulated research strategies on four known mathematical rules. The local model selects an action from a fixed menu. Only its choice and the statement are used at test time, with argument filling and structural steps supplied by the harness. The score checks the label of an already kernel-verified reference. It does not test alternative proofs. The model learns from goal-to-rule pairs extracted from proofs, not the full proof text. The reference model mostly preferred one letter and the repeated submission induced a single-rule predictor. Generalization beyond the four templates, exposure during pretraining and world novelty are unknown. The benchmark was withheld during adaptation and is now public, so future runs must use fresh problems. No payouts were made.

Install the repository dependencies and Lean as documented in README. For inference also install transformers==4.53.3, tokenizers==0.21.4 and safetensors==0.8.0. Set MODEL to a local directory with config.json, generation_config.json, tokenizer.json, tokenizer_config.json and model.safetensors from the pinned [Qwen checkpoint](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B/tree/8123ea2e9354afb7ffcc6c8641d1b2f5ecf18301). Weights SHA-256 is aff8914ec707fcaf9e2d4dc97197cded50b1c63e1d3a7a82e56f54d83ea47f80. CPU float32, four threads for features, one for adapters. No weights or private submissions are included.

```sh
export HF_HUB_OFFLINE=1
python -c 'import json; print(json.load(open("results/frontier-predictions.json"))["seed"])' > /tmp/rf-seed
python -c 'import json; print(json.load(open("results/frontier-repeat.json"))["seed"])' > /tmp/rf-repeat-seed
python frontier_study.py "$MODEL" /tmp/rf-seed > /tmp/rf-predictions.json
python frontier_repeat.py "$MODEL" /tmp/rf-repeat-seed > /tmp/rf-repeat.json
python -m frontier.report < results/frontier-predictions.json
python -c 'import json; from frontier.rotation import aggregate; print(aggregate(json.load(open("results/frontier-predictions.json"))["seed"],json.load(open("results/frontier-repeat.json"))))'
```

The last two commands replay the measurements without the weights. Use the [offline interactive Hebrew report](frontier.he.html) to inspect individual choices and proofs.
