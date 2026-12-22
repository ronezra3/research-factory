# Research Frontier 4 · proof reuse across models

## Design registered before generation

Run three frozen local language models. Use SmolLM2-360M (f8027fd0eaeea54caa13c31d31b9fdc459c38b49), Qwen2.5-Math-1.5B (4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2) and the previous Qwen2.5-Coder-0.5B baseline (8123ea2e9354afb7ffcc6c8641d1b2f5ecf18301). Each model receives the same six historical lemmas. The research miner demonstrates four different derived results. The volume miner specializes a single derived result four times with different constants. All examples must pass Lean with their declared dependencies.

Use twelve paired blocks of four questions each. Each block tests two divisibility results and two binary-string counts. The input variable cycles between n, n + m and n * m. Test the library alone, each miner, both, and eight leave-one-out contexts. Generate one greedy line per prompt with a 32-token ceiling after by. Do not tune on test results. Each checkpoint has 576 attempts. Compare models separately. Report both kernel correctness and the stricter primary metric, a valid proof whose elaborated dependency closure contains the specified earlier lemma and its full ancestry. A bypass proof earns a correctness point only. The chain requirement is a benchmark rule, not a claim that these identities admit no other derivation.

Measure per-unit net gains against the matching deletion with paired quartet sign flips. Adjust across 24 unit-model comparisons with Holm at 0.05. Treat all model and package comparisons as descriptive. Test removal of intermediate history, fabricated edges, shared ancestors, replay and signed settlement. Model a separate hypothetical USD 100 net sale for every chain-qualified solution in each single-miner arm. Each is an independent scenario with 70% creator share and 30% to prior beneficiaries. Pay for each unique formal ancestor only once. Use the verified graph, not prompt mentions. There is no actual sale, royalty entitlement, novelty approval or transfer.

Seed commitment `3dc0b815716bd9be503a6ee1e76899ce6e3f8eae7604c000533e060f9169a20a`.
