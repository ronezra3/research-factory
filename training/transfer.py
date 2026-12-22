"""Three-argument proof completion with a position withheld from every training arm."""

from dataclasses import dataclass
from hashlib import sha256
from random import Random
import re
import torch
from training.language import Transformer, train, VOCAB

WORDS = (*VOCAB, "Nat.add_assoc", "(", ")")
INDEX = {w: i for i, w in enumerate(WORDS)}


@dataclass(frozen=True)
class Example:
    number: int
    position: int
    flip: bool

    @property
    def arguments(self):
        args = list("mn" if self.flip else "nm")
        args.insert(self.position, str(self.number))
        return args

    @property
    def statement(self):
        a, b, c = self.arguments
        return f"{a} + {b} + {c} = {a} + ({b} + {c})"

    @property
    def proof(self):
        return "Nat.add_assoc " + " ".join(self.arguments)

    def tokens(self):
        pieces = re.findall(r"Nat\.[a-z_]+|:=|\S", self.statement + " := " + self.proof)
        return [INDEX[t] for t in ("<bos>", *pieces, "<end>")]


def split(block):
    if block not in range(8):
        raise ValueError("block")
    numbers = list(range(1000, 10000))
    Random(301727).shuffle(numbers)
    values = numbers[block * 80 : (block + 1) * 80]

    def examples(ids, positions):
        return [
            Example(k, pos, flip)
            for k in ids
            for flip in (False, True)
            for pos in positions
        ]

    return {
        "base": examples(values[:24], (0, 2)),
        "train": examples(values[24:48], (0, 2)),
        "familiar": examples(values[48:64], (0, 2)),
        "transfer": examples(values[64:], (1,)),
    }


def validate(data):
    seen = set()
    for name in ("base", "train", "familiar", "transfer"):
        rows = data[name]
        numbers = {x.number for x in rows}
        positions = (1,) if name == "transfer" else (0, 2)
        expected = {
            Example(k, pos, flip)
            for k in numbers
            for flip in (False, True)
            for pos in positions
        }
        if (
            len(numbers) != (24 if name in ("base", "train") else 16)
            or seen & numbers
            or set(rows) != expected
            or len(rows) != len(expected)
            or any(not 1000 <= k <= 9999 for k in numbers)
        ):
            raise ValueError("contamination or malformed split")
        seen.update(numbers)


@torch.no_grad()
def measure(model, rows):
    batch = torch.tensor([r.tokens() for r in rows])
    prompt, target = batch[:, :-8], batch[:, -8:]
    if not torch.all(prompt[:, -1] == INDEX[":="]):
        raise ValueError("bad prompt boundary")
    logits, state = model(prompt)
    predictions = []
    for _ in range(8):
        t = logits[:, -1].argmax(-1, keepdim=True)
        predictions.append(t)
        logits, state = model(t, state)
    prediction = torch.cat(predictions, dim=1)
    teacher, _ = model(batch[:, :-1])
    nll = torch.nn.functional.cross_entropy(teacher[:, -8:].transpose(1, 2), target)
    return {
        "count": len(rows),
        "correct": int((prediction == target).all(dim=1).sum()),
        "first_argument_token": int((prediction[:, 1] == target[:, 1]).sum()),
        "nll": nll.item(),
    }


def adaptation(data, label):
    selected = []
    for j, row in enumerate(data["train"][::2]):
        i = j // 2
        pos = {
            "first": 0,
            "last": 2,
            "balanced": 2 * (i % 2),
            "targeted": 1 if i % 3 == 1 else 2 * (i % 2),
        }[label]
        selected.append(Example(row.number, pos, row.flip))
    return selected


def evaluate_block(
    data, block, warmup=200, steps=80, labels=("first", "last", "balanced")
):
    validate(data)
    torch.set_num_threads(1)
    torch.manual_seed(6100 + block)
    model = Transformer(len(WORDS))
    train(model, data["base"], warmup, 6100 + block)
    frozen = {k: v.detach().clone() for k, v in model.state_dict().items()}
    reference = sha256(
        b"".join(v.numpy().tobytes() for v in frozen.values())
    ).hexdigest()
    arms = {}
    for label in labels:
        model.load_state_dict(frozen)
        selected = adaptation(data, label)
        tokens = train(model, selected, steps, 7100 + block)
        arms[label] = {
            "tokens": tokens,
            **{k: measure(model, data[k]) for k in ("familiar", "transfer")},
        }
    return {"block": block, "reference": reference, "arms": arms}
