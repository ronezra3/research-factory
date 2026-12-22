"""Restricted natural-number equalities, checked by a pinned Lean subprocess."""
from dataclasses import dataclass
from pathlib import Path
import json
import os
import re
import subprocess
import sys
from protocol import ordered

ROOT = Path(__file__).resolve().parents[1]
HEADER = Path(__file__).with_name("Audit.lean")
ALLOWED = {"Nat.add_comm", "Nat.mul_comm", "Nat.add_zero", "Nat.zero_add",
           "Nat.mul_one", "Nat.one_mul", "Nat.add_assoc", "Nat.mul_assoc",
           "Eq.symm", "Eq.trans", "rfl", "n", "(", ")", "+", "*"}


@dataclass(frozen=True)
class Result:
    dependencies: tuple
    constants: tuple
    canonical: str
    bonus: bool
    axioms: tuple = ()


def render(u):
    if not re.fullmatch(r"[0-9n +*()]+=[0-9n +*()]+", u.statement):
        raise ValueError("unsupported statement")
    if not re.fullmatch(r"[A-Za-z0-9_. +*()]+", u.proof):
        raise ValueError("unsupported proof")
    for t in u.proof.replace("(", " ( ").replace(")", " ) ").split():
        if t not in ALLOWED and not re.fullmatch(r"RF\.[a-z][A-Za-z0-9_]*|[0-9]+", t):
            raise ValueError("unsupported term")
    binder = "(n : Nat)" if "n" in u.statement else ""
    return (f"theorem RF.{u.name} {binder} : ({u.statement}) := ({u.proof})\n"
            f"run_cmd Lean.Elab.Command.liftTermElabM do auditRF `RF.{u.name}\n")


def run(source, seconds):
    def lake(*args):
        return subprocess.check_output(["lake","env",*args],cwd=ROOT,
                                       text=True,timeout=15).strip()
    lean = lake("which","lean")
    env = {"LEAN_PATH": lake("printenv","LEAN_PATH")}
    args = [lean,"-j1","--stdin"]
    if sys.platform == "darwin":
        profile = """(version 1)(deny default)
        (allow process-exec sysctl-read mach-lookup file-read* file-map-executable)
        (allow file-write* (literal "/dev/null"))"""
        args = ["/usr/bin/sandbox-exec","-p",profile,*args]
    elif sys.platform == "linux":
        args = ["/usr/bin/bwrap","--die-with-parent","--unshare-all","--ro-bind","/","/",
                "--dev","/dev","--proc","/proc","--tmpfs","/tmp",*args]
    else:
        raise RuntimeError("no sandbox")
    proc = subprocess.run(args, cwd=ROOT, env=env, input=source,
                          text=True,capture_output=True, timeout=seconds)
    if proc.returncode:
        if proc.stderr:
            raise RuntimeError("Lean execution failed")
        raise ValueError("Lean rejected proof")
    return proc.stdout


def verify(units, seconds=30):
    batch = ordered(units)
    source = HEADER.read_text()+"\n"+"".join(map(render,batch))
    output = run(source,seconds)
    records = [json.loads(s[3:]) for s in output.splitlines() if s.startswith("RF:")]
    results = {}
    for u,(name,(constants,statement)) in zip(batch,records,strict=True):
        if name != "RF."+u.name:
            raise ValueError("audit mismatch")
        deps = tuple(sorted(c[3:] for c in constants if c.startswith("RF.")))
        results[u.name] = Result(deps,tuple(sorted(constants)),statement,
                                 deps == tuple(sorted(u.dependencies)))
    return results
