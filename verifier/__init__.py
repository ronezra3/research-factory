"""Restricted natural-number propositions, checked by a pinned Lean subprocess."""

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from protocol import ordered

ROOT = Path(__file__).resolve().parents[1]
HEADER = Path(__file__).with_name("Audit.lean")
VARIABLES = "abckmnxyz"
ALLOWED = {
    *VARIABLES,
    "And.intro",
    "Nat.dvd_mul_right",
    "words",
    "Nat.add_le_add_right",
    "Nat.add_le_add_left",
    "Nat.le_refl",
    "ih",
    "h",
    "Nat.mul_add",
    "Nat.add_mul",
    "Nat.pow_two",
    "Nat.pow_succ",
    "Nat.le_add_right",
    "Nat.le_add_left",
    "Nat.lt_succ_self",
    "Nat.le_succ",
    "Nat.succ_lt_succ",
    "Nat.add_le_add",
    "Nat.le_trans",
    "Nat.lt_trans",
    "Nat.sub_add_cancel",
    "Nat.add_sub_cancel",
    "Nat.zero_le",
    "Nat.succ",
    "Nat.mul_zero",
    "Nat.zero_mul",
    "Nat.one_pow",
    "Nat.pow_one",
    "Nat.pow_zero",
    "congrArg",
    "fun",
    "t",
    "=>",
    "^",
    "-",
    "Nat.add_comm",
    "Nat.mul_comm",
    "Nat.add_zero",
    "Nat.zero_add",
    "Nat.mul_one",
    "Nat.one_mul",
    "Nat.add_assoc",
    "Nat.mul_assoc",
    "Eq.symm",
    "Eq.trans",
    "rfl",
    "n",
    "(",
    ")",
    "+",
    "*",
}


@dataclass(frozen=True)
class Result:
    dependencies: tuple
    constants: tuple
    canonical: str
    graph_matches: bool
    library_matches: tuple
    instances: tuple = ()
    axioms: tuple = ()


def render(u):
    for field in (u.statement, u.proof):
        if len(field) > 4096 or re.search(r"[0-9]{65}", field):
            raise ValueError("term budget")
        depth = 0
        for c in field:
            depth += (c == "(") - (c == ")")
            if not 0 <= depth <= 64:
                raise ValueError("term budget")
        if depth:
            raise ValueError("unbalanced parentheses")
    if "--" in u.statement or "--" in u.proof:
        raise ValueError("unsupported input")
    parts = re.split(r"->|→", u.statement)
    if len(parts) > 2:
        raise ValueError("single hypothesis only")
    goal = parts[-1].strip()
    clauses = goal.split("∧")
    if len(clauses) > 2 or (
        len(clauses) == 2 and (len(parts) != 1 or u.proof.startswith("induct "))
    ):
        raise ValueError("unsupported conjunction")
    for clause in clauses:
        relation(clause.strip())
    premise = ""
    if len(parts) == 2:
        hypothesis = parts[0].strip()
        left, op, right = relation(hypothesis)
        if op == "∣":
            raise ValueError("divisibility premises unsupported")
        if hypothesis.replace(" ", "").replace("<=", "≤") == goal.replace(
            " ", ""
        ).replace("<=", "≤") or (
            left.isdecimal()
            and right.isdecimal()
            and not {
                "=": int(left) == int(right),
                "<": int(left) < int(right),
                "≤": int(left) <= int(right),
            }[op]
        ):
            raise ValueError("vacuous implication")
        premise = f"(h : {hypothesis})"
    variables = " ".join(v for v in VARIABLES if v in u.statement)
    binder = f"({variables} : Nat)" if variables else ""
    if u.proof.startswith("induct "):
        if premise or "k" in variables:
            raise ValueError("induction binder collision")
        fields = u.proof.split("|")
        if len(fields) != 3 or fields[0].strip() not in {
            f"induct {v}" for v in variables.split()
        }:
            raise ValueError("induction syntax")
        v = fields[0].strip()[-1]
        base, step = map(term, fields[1:])
        index = "k" if "k" in step.replace("(", " ").replace(")", " ").split() else "_k"
        proof = f"Nat.rec (motive := fun {v} => {goal}) ({base}) (fun {index} ih => {step}) {v}"
    elif re.match(r"by[ \n]", u.proof):
        proof = tactics(u.proof[2:].strip())
    else:
        proof = term(u.proof)
    return f"theorem RF.{u.name} {binder} {premise} : ({goal}) := ({proof})\n"


def relation(statement):
    side = r"(?:[0-9abckmnxyz +*^()\-]|\bwords\b)+"
    match = re.fullmatch(f"({side})(<=|≤|<|=|∣)({side})", statement)
    if not match:
        raise ValueError("unsupported statement")
    left, op, right = match.groups()
    left, right = left.replace(" ", ""), right.replace(" ", "")
    if left == right:
        raise ValueError("vacuous identity")
    return left, op.replace("<=", "≤"), right


def term(proof):
    if proof.count("(") != proof.count(")"):
        raise ValueError("unbalanced term")
    if not re.fullmatch(r"[A-Za-z0-9_. +*()^=>-]+", proof):
        raise ValueError("unsupported proof")
    for t in proof.replace("(", " ( ").replace(")", " ) ").split():
        if t not in ALLOWED and not re.fullmatch(r"RF\.[a-z][A-Za-z0-9_]*|[0-9]+", t):
            raise ValueError("unsupported term")
    return proof


def run(source, seconds):
    def lake(*args):
        return subprocess.check_output(
            ["lake", "env", *args], cwd=ROOT, text=True, timeout=15
        ).strip()

    lean = os.environ.get("RF_LEAN_BINARY")
    if lean:
        binary = Path(lean)
        if not binary.is_absolute() or binary.name != "lean":
            raise ValueError("expected a trusted absolute Lean binary path")
        version = (ROOT / "lean-toolchain").read_text().strip().split(":v")[-1]
        if f"version {version}," not in subprocess.check_output(
            [lean, "--version"], text=True, timeout=15
        ):
            raise ValueError("unexpected Lean version")
        manifest = json.loads((ROOT / "lake-manifest.json").read_text())
        libs = [
            ROOT
            / ".lake"
            / "packages"
            / dep["name"]
            / ".lake"
            / "build"
            / "lib"
            / "lean"
            for dep in reversed(manifest["packages"])
        ]
        env = {"LEAN_PATH": os.pathsep.join(str(d) for d in libs if d.is_dir())}
    else:
        lean = lake("which", "lean")
        env = {"LEAN_PATH": lake("printenv", "LEAN_PATH")}
    args = [lean, "-j1", "--stdin"]
    if sys.platform == "darwin":
        profile = """(version 1)(deny default)
        (allow sysctl-read mach-lookup file-read-metadata)
        (allow process-exec file-map-executable)
        (allow file-read* file-map-executable
          (subpath (param "TOOLCHAIN")) (subpath (param "LAKE"))
          (subpath "/usr") (subpath "/System") (subpath "/dev") (subpath "/private/etc") (subpath "/Library")
          (subpath "/private/preboot") (subpath "/private/var/db/dyld") (literal "/") (literal "/dev/null"))
        (allow file-write* (literal "/dev/null"))"""
        args = [
            "/usr/bin/sandbox-exec",
            "-D",
            f"LEAN={Path(lean).resolve()}",
            "-D",
            f"TOOLCHAIN={Path(lean).resolve().parents[1]}",
            "-D",
            f"LAKE={ROOT / '.lake'}",
            "-p",
            profile,
            *args,
        ]
    elif sys.platform == "linux":
        args = [
            "/usr/bin/bwrap",
            "--die-with-parent",
            "--unshare-all",
            "--ro-bind",
            "/usr",
            "/usr",
            "--ro-bind-try",
            "/lib",
            "/lib",
            "--ro-bind-try",
            "/lib64",
            "/lib64",
            "--ro-bind",
            str(ROOT / ".lake"),
            str(ROOT / ".lake"),
            "--ro-bind",
            str(Path(lean).resolve().parents[1]),
            str(Path(lean).resolve().parents[1]),
            "--chdir",
            str(ROOT),
            "--dev",
            "/dev",
            "--proc",
            "/proc",
            *args,
        ]
    else:
        raise RuntimeError("no sandbox")
    args = [
        sys.executable,
        "-I",
        str(HEADER.with_name("limits.py")),
        str(seconds),
        *args,
    ]
    proc = subprocess.run(
        args,
        cwd=ROOT,
        env=env,
        input=source,
        text=True,
        capture_output=True,
        timeout=seconds,
    )
    if proc.returncode:
        if proc.stderr or proc.returncode < 0:
            raise RuntimeError("Lean execution failed")
        raise ValueError("Lean rejected proof")
    return proc.stdout


def verify(units, seconds=30):
    batch = ordered(units)
    source = HEADER.read_text() + "\n" + "".join(map(render, batch))
    names = ", ".join("`RF." + u.name for u in batch)
    source += f"run_cmd Lean.Elab.Command.liftTermElabM do auditRF #[{names}]\n"
    output = run(source, seconds)
    records = [json.loads(s[3:]) for s in output.splitlines() if s.startswith("RF:")]
    results = {}
    for u, (name, (constants, (statement, (matches, instances)))) in zip(
        batch, records, strict=True
    ):
        if name != "RF." + u.name:
            raise ValueError("audit mismatch")
        deps = tuple(sorted(c[3:] for c in constants if c.startswith("RF.")))
        results[u.name] = Result(
            deps,
            tuple(sorted(constants)),
            statement,
            deps == tuple(sorted(u.dependencies)),
            tuple(matches),
            tuple(sorted(instances)),
        )
    return results


class Registry:
    """Private, append-only local corpus. Replays prior proofs for small experiments."""

    corpus = "rf.local.v1 + Mathlib.Data.Nat.Basic v4.19.0"
    method = "pinned elaborated statement printing and structural library comparison"

    def __init__(self):
        self.units = ()
        self.statements = set()

    def accept(self, units, seconds=30):
        fresh = ordered(units, [u.name for u in self.units])
        all_units = self.units + fresh
        checked = verify(all_units, seconds)
        additions = {u.name: checked[u.name] for u in fresh}
        keys = {result.canonical for result in additions.values()}
        if len(keys) != len(fresh) or self.statements.intersection(keys):
            raise ValueError("duplicate local statement")
        self.units = all_units
        self.statements.update(keys)
        return additions


def tactics(text):
    """Rebuild a short linear tactic script from checked tokens only."""
    steps = re.split(r"[;\n]", text)
    if not 1 <= len(steps) <= 8:
        raise ValueError("tactic budget")
    checked = []
    for step in steps:
        step = step.strip()
        if step in {"constructor", "assumption", "rfl", "symm"}:
            checked.append(step)
        elif m := re.fullmatch(r"(exact|apply) +(.+)", step):
            checked.append(m[1] + " " + term(m[2]))
        elif m := re.fullmatch(r"rw *\[([^\[\]]+)\]", step):
            rules = m[1].split(",")
            if len(rules) > 4:
                raise ValueError("rewrite budget")
            refs = []
            for rule in rules:
                value = rule.strip()
                left = value.startswith("←")
                body = value.removeprefix("←").strip()
                if not body:
                    raise ValueError("empty rewrite")
                refs.append(("← " if left else "") + term(body))
            checked.append("rw [" + ", ".join(refs) + "]")
        else:
            raise ValueError("unsupported tactic")
    return "by " + "; ".join(checked)
