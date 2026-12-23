# Experimental computationally verifiable science

This parallel protocol does not replace the production/legacy Lean path or authorize payment. All observations are local, public synthetic experiments or public benchmark samples. The pilot is not remotely attested and is not suitable for private research secrets.

- `science/schema.py`: bounded versioned JSON, no miner-supplied executable code.
- `science/domains.py`: exact instance checkers for weighted paths, linear-model invariants, toy integer resource/flux optimization and single-qubit Clifford circuits; no claims of biology efficacy.
- `science/academic.py`, `academic_v4.py`, `closure.py`: reusable contextual rewrites, exact equivalence, trace-bound citations, generalized semantic duplicate detection and indexed search of known decreasing rewrites. Novelty is only relative to the declared finite corpus, **not world literature**.
- `science/empirical.py`: development-data reproducibility, anchored public dataset citation, held-out split and multiplicity/attempt gates. Public datasets do not provide production confidentiality. Neither a split nor associations establish causal truth or independent replication.
- `science/paper_gate.py`: one versioned paper envelope; distinct correctness, novelty, discovery, provenance/citation, and model uplift fields. No unsupported claim receives a reward. A novel task instance is not automatically a new general discovery. Paper-level composition and utility eligibility remain provisional.
- `science/worker.py`: local signed aggregate receipt over an encrypted v2 instance package using the existing vault interface. Separate v3/v4/v5 claim and utility receipt integration, durable quotas/registry, confidential training, formal Lean routing, independent workers and royalty accounting are still required.
- `science/experiment.py`, `miner_study.py`, `uplift.py`, `academic_study.py`, `academic_v4.py`, `academic_learning.py`, `knowledge_learning.py`, `closure_study.py`, `empirical.py`, `selection_bias.py`, `differential.py`: actual reproducible local experiments. Use Python 3.12+ with NumPy, cryptography and scikit-learn.

Run the new suite: `python -m unittest discover -s tests -p 'test_*science.py'`.
Run experiments with `python -m science.<module>` (from the repo root). The first grid also accepts `--raw /tmp/raw.csv`; empirical and learning tests use bundled public datasets and local CPU. No wallet, external LLM or API needed. Raw throughput timings are host-specific. The strong miner is an algorithmic specialist or dispatcher, not a trained frontier scientist. Models are small ridge search policies, not LLM fine-tuning. The machine-readable outputs are experimental data; no absolute conclusions of scientific originality or market value follow.
