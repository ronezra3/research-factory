# Research Frontier 2 · free term generation

Freeze the same Qwen2.5-Coder-0.5B checkpoint as the first contest. This experiment measures in-context learning from complete submissions. No answer choices, reference proof fragments for the test goal, generated argument filling, reranking or repair. Two identical formatting exemplars precede each context. Generate the first line after the Lean declaration greedily, up to 48 new tokens per problem. Accept proof terms in the local restricted verifier language, also allowing a leading single-line by exact. Unsupported tactics, unsafe terms and failed checks score zero. Infrastructure failures abort scoring.

Keep the same four composite, four repetitive and four diverse control examples. Use 24 fresh literals on six blocks of four rules. Blocks use direct goals twice, composite substitutions twice, conjunction once and a lifted equation or inequality once. Each submission receives the same problem and generation budget. Report actual input lengths separately. Evaluate base, research, volume, joint, diverse and eight leave-one-out contexts. Removing an example preserves the order of the others. For each unit count gains minus regressions versus its own package without that example. These conditional effects can overlap. Do not sum them to infer package gains.

Reward policy for this class requires a positive net package gain. Limit the sum of credited marginal weights per package to the package gain. Discount uncertainty across six paired blocks and retain the proof, novelty, citation and budget gates. No claim of novelty and no actual payment from a synthetic experiment.

Seed commitment `7fb98b779e32a2f002e7d5929763657ad682ab8e167567f0d4d2186a69ed08ea`.
