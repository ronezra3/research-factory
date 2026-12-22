"""Offline next-token model for the bounded Lean proof-completion experiment."""

from dataclasses import dataclass
from hashlib import sha256
from random import Random
import re

import torch
from torch import nn
from attribution import exact

VOCAB = (
    "<bos>",
    "n",
    "m",
    "+",
    "*",
    "=",
    ":=",
    "Nat.add_comm",
    "Nat.mul_comm",
    *tuple("0123456789"),
    "<end>",
)
TOKEN = {word: i for i, word in enumerate(VOCAB)}
ARMS = {
    frozenset(): "control",
    frozenset({"add"}): "add",
    frozenset({"mul"}): "mul",
    frozenset({"add", "mul"}): "both",
}


@dataclass(frozen=True)
class Row:
    number: int
    op: str
    reverse: bool
    variable: str

    @property
    def args(self):
        a, b = self.variable, str(self.number)
        return (b, a) if self.reverse else (a, b)

    @property
    def statement(self):
        a, b = self.args
        return f"{a} {self.op} {b} = {b} {self.op} {a}"

    @property
    def proof(self):
        return (
            ("Nat.add_comm" if self.op == "+" else "Nat.mul_comm")
            + " "
            + " ".join(self.args)
        )

    def tokens(self):
        pieces = re.findall(r"Nat\.[a-z_]+|:=|\S", self.statement + " := " + self.proof)
        return [TOKEN[w] for w in ("<bos>", *pieces, "<end>")]


def build(seed, digits=2, block=0):
    if digits not in (2, 3) or not 0 <= block < 10 ** (digits - 2):
        raise ValueError("split")
    numbers = list(range(10 ** (digits - 1), 10**digits))
    Random(seed).shuffle(numbers)
    numbers = numbers[block * 90 : (block + 1) * 90]
    data = {}
    for split, values in (
        ("base", numbers[:24]),
        ("train", numbers[24:48]),
        ("dev", numbers[48:60]),
        ("final", numbers[60:]),
    ):
        data[split] = [
            Row(k, op, reverse, ("n", "m")[j % 2])
            for j, k in enumerate(values)
            for reverse in (False, True)
            for op in ("+", "*")
        ]
    return data


class ProofLM(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(len(VOCAB), 32)
        self.rnn = nn.GRU(32, 64, batch_first=True)
        self.head = nn.Linear(64, len(VOCAB))

    def forward(self, x, state=None):
        h, state = self.rnn(self.embed(x), state)
        return self.head(h), state


class Transformer(nn.Module):
    def __init__(self, vocab_size=len(VOCAB)):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, 48)
        self.position = nn.Embedding(32, 48)
        self.layers = nn.ModuleList(
            [
                nn.TransformerEncoderLayer(
                    48, 4, 96, dropout=0.0, batch_first=True, norm_first=True
                )
                for _ in range(2)
            ]
        )
        self.head = nn.Sequential(nn.LayerNorm(48), nn.Linear(48, vocab_size))

    def forward(self, x, state=None):
        if state is not None:
            x = torch.cat((state, x), 1)
        length = x.size(1)
        h = self.embed(x) + self.position(torch.arange(length))
        mask = torch.ones(length, length, dtype=torch.bool).triu(1)
        for layer in self.layers:
            h = layer(h, src_mask=mask)
        return self.head(h), x


def train(model, rows, steps, seed):
    batch = torch.tensor([r.tokens() for r in rows])
    rng = torch.Generator().manual_seed(seed)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.006)
    for _ in range(steps):
        x = batch[torch.randint(len(rows), (16,), generator=rng)]
        logits, _ = model(x[:, :-1])
        loss = nn.functional.cross_entropy(logits.transpose(1, 2), x[:, 1:])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return steps * 16 * (batch.size(1) - 1)


@torch.no_grad()
def score(model, rows):
    batch = torch.tensor([r.tokens() for r in rows])
    width = len(str(rows[0].number)) + 3
    prompt = batch[:, :-width]
    target = batch[:, -width:]
    assert torch.all(prompt[:, -1] == TOKEN[":="])
    logits, state = model(prompt)
    predictions = []
    for _ in range(width):
        token = logits[:, -1].argmax(-1, keepdim=True)
        predictions.append(token)
        logits, state = model(token, state)
    pred = torch.cat(predictions, 1)
    matches = (pred == target).all(dim=1)
    full, _ = model(batch[:, :-1])
    nll = nn.functional.cross_entropy(full[:, -width:].transpose(1, 2), target).item()
    return {
        "correct": int(matches.sum()),
        "examples": len(rows),
        "forward": int(matches[[not r.reverse for r in rows]].sum()),
        "reverse": int(matches[[r.reverse for r in rows]].sum()),
        "proof_nll": nll,
        "head_correct": int((pred[:, 0] == target[:, 0]).sum()),
    }


def validate(data):
    seen = set()
    for rows in data.values():
        numbers = {r.number for r in rows}
        if seen & numbers or len(set(rows)) != len(rows):
            raise ValueError("data overlap")
        seen.update(numbers)


def run_trial(data, seed, steps=80, warmup=200, architecture="gru"):
    validate(data)
    torch.set_num_threads(1)
    torch.manual_seed(1729)
    model = {"gru": ProofLM, "transformer": Transformer}[architecture]()
    train(model, data["base"], warmup, 1729)
    frozen = {k: v.detach().clone() for k, v in model.state_dict().items()}
    digest = sha256(b"".join(t.numpy().tobytes() for t in frozen.values())).hexdigest()
    results = {}
    baseline = score(model, data["final"])
    for subset, label in ARMS.items():
        model.load_state_dict(frozen)
        rows = [
            r
            for r in data["train"]
            if r.reverse == (("add" if r.op == "+" else "mul") not in subset)
        ]
        tokens = train(model, rows, steps, seed + 1000)
        results[label] = dict(
            score(model, data["final"]),
            tokens=tokens,
            dev=score(model, data["dev"])["correct"],
        )
    attribution = exact(["add", "mul"], lambda s: results[ARMS[s]]["correct"])
    return {
        "seed": seed,
        "reference": digest,
        "parameters": sum(p.numel() for p in model.parameters()),
        "baseline": baseline,
        "arms": results,
        "shapley": {k: float(v) for k, v in attribution.items()},
    }


def certify(data):
    from protocol import Unit
    from verifier import verify

    units = [
        Unit(
            f"example{i}", row.statement, row.proof, row.statement + " := " + row.proof
        )
        for i, row in enumerate(r for split in data.values() for r in split)
    ]
    checked = verify(units, seconds=120)
    if len(checked) != len(units):
        raise ValueError("missing references")
    return len(checked)


def balanced_trial(data, seed, steps=80, warmup=200):
    validate(data)
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    model = Transformer()
    train(model, data["base"], warmup, seed)
    frozen = {k: v.detach().clone() for k, v in model.state_dict().items()}
    digest = sha256(b"".join(t.numpy().tobytes() for t in frozen.values())).hexdigest()
    results = {}
    for label, reverse in (("forward", False), ("reverse", True), ("balanced", None)):
        model.load_state_dict(frozen)
        rows = [
            r
            for j, r in enumerate(data["train"])
            if r.reverse == (j // 4 % 4 >= 2 if reverse is None else reverse)
        ]
        tokens = train(model, rows, steps, seed + 1000)
        results[label] = dict(score(model, data["final"]), tokens=tokens)
    return dict(seed=seed, arms=results, reference=digest)
