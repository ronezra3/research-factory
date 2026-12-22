"""Generate complete Lean scripts from a pinned local checkpoint using MLX."""

from pathlib import Path
from copy import deepcopy
import json
import sys
from frontier.lineage import contexts, prefix, tasks
from frontier.free import declaration

MODELS = {"smol": "SmolLM2-360M", "coder": "qwen", "math": "Qwen2.5-Math-1.5B"}


def run(root, seed, name, destination):
    import mlx.core as mx
    from mlx_lm import batch_generate, load
    from mlx_lm.models.cache import make_prompt_cache
    from mlx.utils import tree_flatten

    path = root / MODELS[name]
    mx.set_cache_limit(256 * 1024 * 1024)
    model, tok = load(str(path.resolve()))
    params = sum(p.size for _, p in tree_flatten(model.parameters()))
    questions = [
        tok.encode(declaration(u) + " by", add_special_tokens=False)
        for u in tasks(seed)
    ]
    done = set()
    if destination.exists():
        for line in destination.read_text().splitlines():
            row = json.loads(line)
            if (row["device"], row["model"], row["seed"]) != ("mlx", name, seed):
                raise ValueError("incompatible run")
            done.add(row["arm"])
    with destination.open("a") as f:
        for arm, indices in contexts().items():
            if arm in done:
                continue
            pre = tok.encode(prefix(indices), add_special_tokens=False)
            cache = make_prompt_cache(model)
            mx.eval(model(mx.array([pre]), cache=cache))
            terms = []
            lengths = []
            for j in range(0, 48, 12):
                batch = questions[j : j + 12]
                out = batch_generate(
                    model,
                    tok,
                    batch,
                    prompt_caches=[deepcopy(cache) for _ in batch],
                    max_tokens=32,
                    return_token_ids=True,
                    prefill_batch_size=4,
                    completion_batch_size=12,
                )
                for text, ids in zip(out.texts, out.token_ids, strict=True):
                    terms.append("by " + text.split("\n", 1)[0].strip())
                    lengths.append(len(ids))
                mx.clear_cache()
            print(
                json.dumps(
                    dict(
                        device="mlx",
                        model=name,
                        parameters=params,
                        seed=seed,
                        arm=arm,
                        terms=terms,
                        inputs=[len(pre) + len(q) for q in questions],
                        outputs=lengths,
                    )
                ),
                file=f,
                flush=True,
            )


if __name__ == "__main__":
    run(
        Path(sys.argv[1]),
        Path(sys.argv[2]).read_text().strip(),
        sys.argv[3],
        Path(sys.argv[4]),
    )
