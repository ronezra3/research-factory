"""Individual fixed example replacements in a public synthetic corpus."""

from hashlib import sha256
from random import Random
import torch
from training.language import ProofLM, Transformer, Row, train, score, validate

MODELS = {"gru": ProofLM, "transformer": Transformer}
PLAYERS = ("add_forward", "add_reverse", "mul_forward", "mul_reverse")


def corpus(block):
    if block not in range(16):
        raise ValueError("block")
    return make_block(shuffle(), block)


def shuffle():
    old = list(range(1000, 10000))
    Random(301727).shuffle(old)
    numbers = sorted(old[640:])
    Random(521406).shuffle(numbers)
    return numbers


def make_block(numbers, block):
    start = 8 + 68 * block
    part = numbers[start : start + 68]

    def row(n, i):
        return Row(n, "+" if i % 4 < 2 else "*", bool(i % 2), "nm"[i % 2])

    def expand(values):
        return [
            Row(n, op, reverse, "nm"[i % 2])
            for i, n in enumerate(values)
            for op in "+*"
            for reverse in (False, True)
        ]

    return dict(
        base=expand(part[:24]),
        common=[row(n, i) for i, n in enumerate(part[24:36])],
        candidates=[row(numbers[2 * i], i) for i in range(4)],
        controls=[row(numbers[2 * i + 1], i) for i in range(4)],
        final=expand(part[36:]),
    )


def trial(data, block, architecture, warmup=200, steps=16):
    validate(data)
    if data != corpus(block):
        raise ValueError("unexpected protocol inputs")
    return paired_fits(data, block, architecture, warmup, steps)


def paired_fits(data, block, architecture, warmup, steps):
    validate(data)
    torch.set_num_threads(1)
    torch.manual_seed(8500 + block)
    model = MODELS[architecture]()
    train(model, data["base"], warmup, 8500 + block)
    frozen = {k: v.detach().clone() for k, v in model.state_dict().items()}
    reference = sha256(
        b"".join(v.numpy().tobytes() for v in frozen.values())
    ).hexdigest()
    arms = []
    for mask in range(16):
        model.load_state_dict(frozen)
        rows = data["common"] + [
            data["candidates" if mask & (1 << i) else "controls"][i] for i in range(4)
        ]
        batch = torch.tensor([r.tokens() for r in rows])
        optimizer = torch.optim.AdamW(model.parameters(), lr=0.006)
        for _ in range(steps):
            logits, _ = model(batch[:, :-1])
            loss = torch.nn.functional.cross_entropy(
                logits.transpose(1, 2), batch[:, 1:]
            )
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        arms.append(
            dict(
                mask=mask,
                tokens=steps * 16 * (batch.shape[1] - 1),
                **score(model, data["final"]),
            )
        )
    return dict(block=block, architecture=architecture, reference=reference, arms=arms)
