"""Restricted natural-number equalities, checked by a pinned Lean subprocess."""

import json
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
    bonus: bool
    library_matches: tuple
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
    side = r"[0-9abckmnxyz +*^()\-]+"
    match = re.fullmatch(f"({side})(<=|≤|<|=)({side})", u.statement)
    if not match or "--" in u.statement or "--" in u.proof:
        raise ValueError("unsupported statement")
    if not re.fullmatch(r"[A-Za-z0-9_. +*()^=>-]+", u.proof):
        raise ValueError("unsupported proof")
    for t in u.proof.replace("(", " ( ").replace(")", " ) ").split():
        if t not in ALLOWED and not re.fullmatch(r"RF\.[a-z][A-Za-z0-9_]*|[0-9]+", t):
            raise ValueError("unsupported term")
    left, relation, right = match.groups()
    if left.replace(" ", "") == right.replace(" ", ""):
        raise ValueError("vacuous identity")
    variables = " ".join(v for v in VARIABLES if v in u.statement)
    binder = f"({variables} : Nat)" if variables else ""
    return f"theorem RF.{u.name} {binder} : ({u.statement}) := ({u.proof})\n"


def run(source, seconds):
    def lake(*args):
        return subprocess.check_output(
            ["lake", "env", *args], cwd=ROOT, text=True, timeout=15
        ).strip()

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
    for u, (name, (constants, (statement, matches))) in zip(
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
