"""Offline Qwen inference. JSONL shards resume at completed batch boundaries."""

import json
from pathlib import Path
import sys
import torch
from frontier.free import arms, declaration
from frontier.challenge import prefix, tasks


@torch.inference_mode()
def decode(model, tok, context, questions):
    device = model.device
    pre = tok(context, return_tensors="pt", add_special_tokens=False).input_ids.to(
        device
    )
    cache = model.model(pre, use_cache=True).past_key_values
    cache.batch_repeat_interleave(len(questions))
    batch = tok(questions, return_tensors="pt", padding=True, add_special_tokens=False)
    ids = batch.input_ids.to(device)
    mask = torch.cat(
        (
            torch.ones(len(questions), pre.shape[1], dtype=torch.long),
            batch.attention_mask,
        ),
        1,
    ).to(device)
    counts = mask.sum(1).tolist()
    lines = [None] * len(questions)
    generated = [[] for _ in lines]
    for _ in range(32):
        pos = (mask.cumsum(-1) - 1).clamp_min(0)[:, -ids.shape[1] :]
        out = model(
            input_ids=ids,
            position_ids=pos,
            attention_mask=mask,
            past_key_values=cache,
            use_cache=True,
            logits_to_keep=1,
        )
        cache = out.past_key_values
        if not torch.isfinite(out.logits).all().item():
            raise RuntimeError("non-finite logits")
        ids = out.logits[:, -1].argmax(-1, keepdim=True)
        mask = torch.cat((mask, torch.ones_like(ids)), 1)
        for i, t in enumerate(ids.flatten().tolist()):
            if lines[i] is not None:
                continue
            generated[i].append(t)
            text = tok.decode(generated[i], skip_special_tokens=True)
            if "\n" in text or t == tok.eos_token_id:
                lines[i] = text.split("\n", 1)[0].strip()
        if None not in lines:
            break
    return dict(
        terms=[
            "by " + (s if s is not None else tok.decode(g).strip())
            for s, g in zip(lines, generated, strict=True)
        ],
        inputs=counts,
        outputs=[len(g) for g in generated],
    )


def run(path, seed, destination):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(4)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(
        path, local_files_only=True, padding_side="left"
    )
    model = (
        AutoModelForCausalLM.from_pretrained(
            path,
            local_files_only=True,
            torch_dtype=torch.float16 if device == "mps" else torch.float32,
            attn_implementation="eager",
        )
        .to(device)
        .eval()
    )
    questions = [declaration(u) + " by" for u in tasks(seed)]
    done = set()
    if destination.exists():
        for line in destination.read_text().splitlines():
            row = json.loads(line)
            if row["seed"] != seed or row["device"] != device:
                raise ValueError("incompatible run")
            done.add((row["arm"], row["start"]))
    with destination.open("a") as f:
        for name, indices in arms().items():
            for start in range(0, len(questions), 48):
                if (name, start) in done:
                    continue
                record = decode(
                    model, tok, prefix(indices), questions[start : start + 48]
                )
                print(
                    json.dumps(
                        dict(arm=name, start=start, seed=seed, device=device, **record)
                    ),
                    file=f,
                    flush=True,
                )


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]).read_text().strip(), Path(sys.argv[3]))
