"""Batch-screen proof terms. Recheck survivors with the ordinary zero-axiom audit."""

from dataclasses import replace
from verifier import HEADER, render, run, verify


def audited(batch):
    # Lean can install a declaration while also issuing an error. The
    # preliminary screen cannot authorize a proof. Isolate failed declarations.
    try:
        checks = verify(batch, 120)
    except ValueError as error:
        if str(error) != "Lean rejected proof":
            raise
        if len(batch) == 1:
            return set()
        mid = len(batch) // 2
        return audited(batch[:mid]) | audited(batch[mid:])
    if set(checks) != {u.name for u in batch} or any(
        c.dependencies for c in checks.values()
    ):
        raise RuntimeError("audit mismatch")
    return set(checks)


def accepted(pairs):
    candidates = {}
    for i, (unit, text) in enumerate(pairs):
        term = text.strip()
        if not term or "RF." in term or "\n" in text or "\r" in text:
            continue
        u = replace(unit, name=f"trial{i}", proof=term, dependencies=())
        try:
            render(u)
        except ValueError:
            continue
        candidates[u.name] = u
    passed = set()
    values = list(candidates.values())
    for offset in range(0, len(values), 128):
        passed.update(screen(values[offset : offset + 128]))
    return [f"trial{i}" in passed for i in range(len(pairs))]


def screen(batch):
    # Synchronous elaboration prevents diagnostics arriving after a verdict.
    # Each command is checked in a fresh copy of the same initial environment.
    source = (
        HEADER.read_text()
        + """
open Lean.Elab.Command
set_option Elab.async false
set_option linter.unusedTactic false
set_option linter.unreachableTactic false
elab "rf_candidate " tag:str cmd:command : command => do
  let old ← get
  try
    elabCommand cmd
    let msgs := (← get).messages
    unless msgs.hasErrors do
      let n := Name.str `RF tag.getString
      if let some (.thmInfo _) := (← getEnv).find? n then
        if (← collectAxioms n).isEmpty then
          IO.println ("PASS " ++ tag.getString)
  catch _ => pure ()
  finally
    set old
"""
    )
    for u in batch:
        source += f'rf_candidate "{u.name}" ' + render(u)
    source += 'run_cmd IO.println "CHECKED"\n'
    try:
        lines = run(source, 120).splitlines()
    except ValueError as error:
        if str(error) != "Lean rejected proof":
            raise
        # Malformed syntax can be rejected by the parser before the command runs.
        return audited(batch)
    if not lines or lines[-1] != "CHECKED":
        raise RuntimeError("screen incomplete")
    names = {s[5:] for s in lines if s.startswith("PASS ")}
    survivors = [u for u in batch if u.name in names]
    return audited(survivors) if survivors else set()
