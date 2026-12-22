"""Free Lean term generation from a frozen local checkpoint."""

from random import Random
from frontier.tasks import make, submissions
from protocol import Unit
from verifier import render


def goals(seed):
    numbers = Random(seed).sample(range(100, 1000), 24)
    return [
        make(f"g{i}", n, i % 4, (0, 1, 2, 3, 0, 1)[i // 4], i // 4)
        for i, n in enumerate(numbers)
    ]


def arms():
    result = {
        "base": [],
        "research": list(range(4)),
        "volume": list(range(4, 8)),
        "joint": list(range(8)),
        "diverse": list(range(8, 12)),
    }
    for i in range(8):
        result[f"without{i}"] = [
            j for j in result["research" if i < 4 else "volume"] if i != j
        ]
    return result


def anchors():
    return [
        Unit("zero", "0 + n = n", "Nat.zero_add n", "format"),
        Unit("one", "n * 1 = n", "Nat.mul_one n", "format"),
    ]


def declaration(u):
    from dataclasses import replace

    return (
        render(replace(u, proof="rfl"))
        .split(":=")[0]
        .replace("theorem RF." + u.name, "example")
        + ":="
    )


def prompt(goal, examples):
    examples = anchors() + [e.unit for e in examples]
    prefix = "import Mathlib\n\n" + "".join(
        declaration(u) + " " + u.proof + "\n" for u in examples
    )
    return prefix + declaration(goal)


def decode(model, tok, prompts):
    import torch

    batch = tok(prompts, padding=True, return_tensors="pt", add_special_tokens=False)
    ids, mask = batch.input_ids, batch.attention_mask
    counts = mask.sum(1).tolist()
    cache = None
    generated = [[] for _ in prompts]
    lines = [None] * len(prompts)
    with torch.inference_mode():
        for _ in range(48):
            positions = (mask.cumsum(-1) - 1).clamp_min(0)[:, -ids.size(1) :]
            out = model(
                input_ids=ids,
                attention_mask=mask,
                position_ids=positions,
                past_key_values=cache,
                use_cache=True,
                logits_to_keep=1,
            )
            cache = out.past_key_values
            ids = out.logits[:, -1].argmax(-1, keepdim=True)
            mask = torch.cat([mask, torch.ones_like(ids)], 1)
            for j, v in enumerate(ids.flatten().tolist()):
                if lines[j] is not None:
                    continue
                generated[j].append(v)
                text = tok.decode(generated[j], skip_special_tokens=True)
                if "\n" in text or v == tok.eos_token_id:
                    lines[j] = text.split("\n", 1)[0].strip()
            if all(line is not None for line in lines):
                break
    return dict(
        inputs=counts,
        outputs=[len(g) for g in generated],
        terms=[
            line if line is not None else tok.decode(g).strip()
            for line, g in zip(lines, generated, strict=True)
        ],
    )


def run(path, seed):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM

    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(
        path, local_files_only=True, padding_side="left"
    )
    model = AutoModelForCausalLM.from_pretrained(
        path,
        local_files_only=True,
        torch_dtype=torch.float32,
        attn_implementation="sdpa",
    ).eval()
    units = submissions()
    for name, indices in arms().items():
        examples = [units[i] for i in indices]
        prompts = [prompt(row.unit, examples) for row in goals(seed)]
        yield dict(arm=name, **decode(model, tok, prompts))


if __name__ == "__main__":
    from pathlib import Path
    import sys
    import json

    seed = Path(sys.argv[2]).read_text().strip()
    for record in run(sys.argv[1], seed):
        print(json.dumps(record), flush=True)
