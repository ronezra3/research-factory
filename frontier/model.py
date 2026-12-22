"""Offline pretrained inference and rank-two adaptation of four output rows."""

import math
import torch


def adapt(x, logits, labels, mask, seed=173):
    if len(labels) != 8 or not 0 <= mask < 256:
        raise ValueError("expected eight slots")
    active = torch.tensor([(mask >> j) & 1 for j in range(8)])
    a = (
        torch.randn(x.size(1), 2, generator=torch.Generator().manual_seed(seed))
        / math.sqrt(x.size(1))
    ).requires_grad_()
    b = torch.zeros(2, 4, requires_grad=True)
    opt = torch.optim.Adam([a, b], lr=0.01)
    for _ in range(16):
        z = logits[:8] + x[:8] @ a @ b
        losses = torch.nn.functional.cross_entropy(z, labels, reduction="none")
        opt.zero_grad()
        (losses @ active.float() / 8).backward()
        opt.step()
    return (logits[8:] + x[8:] @ a @ b).detach()


@torch.no_grad()
def encode(path, rows):
    from transformers import AutoTokenizer, AutoModelForCausalLM

    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        path,
        local_files_only=True,
        torch_dtype=torch.float32,
        attn_implementation="eager",
    ).eval()
    letters = [tok.encode(c, add_special_tokens=False) for c in "ABCD"]
    if any(len(v) != 1 for v in letters):
        raise ValueError("letter tokenization")
    features = []
    counts = []
    for start in range(0, len(rows), 8):
        batch = tok(
            [r.prompt() for r in rows[start : start + 8]],
            padding=True,
            return_tensors="pt",
        )
        sizes = batch.attention_mask.sum(-1)
        counts.extend(sizes.tolist())
        out = model.model(**batch, use_cache=False).last_hidden_state
        features.append(out[torch.arange(len(sizes)), sizes - 1])
    h = torch.cat(features)
    logits = h @ model.lm_head.weight[[v[0] for v in letters]].T
    return (
        h / h.square().mean(-1, keepdim=True).sqrt(),
        logits,
        counts,
        sum(p.numel() for p in model.parameters()),
    )
