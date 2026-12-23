"""Batch-screen proof terms. Recheck survivors with the ordinary zero-axiom audit."""

import re
from dataclasses import replace
from verifier import HEADER, render, run, verify


def audited(batch, history):
    # Lean can install a declaration while also issuing an error. The
    # preliminary screen cannot authorize a proof. Isolate failed declarations.
    try:
        checks = verify(history + batch, 120)
    except ValueError as error:
        if str(error) != "Lean rejected proof":
            raise
        if len(batch) == 1:
            return {}
        mid = len(batch) // 2
        return audited(batch[:mid], history) | audited(batch[mid:], history)
    allowed = {u.name for u in history}
    if set(checks) != {u.name for u in history + batch} or any(
        not set(r.dependencies) <= allowed for r in checks.values()
    ):
        raise RuntimeError("audit mismatch")
    return {u.name: checks[u.name].dependencies for u in batch}


def accepted(pairs):
    return [deps is not None for deps in dependency_checks(pairs, [])]


def dependency_checks(pairs, history):
    history = list(history)
    allowed = {u.name for u in history}
    if history:
        checks = verify(history, 120)
        if any(not r.graph_matches for r in checks.values()):
            raise ValueError("unverified historical edge")
    candidates = {}
    for i, (unit, text) in enumerate(pairs):
        term = text.strip()
        refs = set(re.findall(r"RF\.([A-Za-z0-9_]+)", term))
        if not term or not refs <= allowed or "\n" in text or "\r" in text:
            continue
        # These hints only order declarations. Credit uses the audited term constants.
        u = replace(
            unit, name=f"trial{i}", proof=term, dependencies=tuple(sorted(refs))
        )
        if u.name in allowed:
            raise ValueError("reserved trial name")
        try:
            render(u)
        except ValueError:
            continue
        candidates[u.name] = u
    passed = {}
    values = list(candidates.values())
    for offset in range(0, len(values), 128):
        passed.update(screen(values[offset : offset + 128], history))
    return [passed.get(f"trial{i}") for i in range(len(pairs))]


def screen(batch, history):
    # Synchronous elaboration prevents diagnostics arriving after a verdict.
    # Each command is checked in a fresh copy of the same initial environment.
    source = (
        HEADER.read_text()
        + "\n"
        + "".join(map(render, history))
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
        return audited(batch, history)
    if not lines or lines[-1] != "CHECKED":
        raise RuntimeError("screen incomplete")
    names = {s[5:] for s in lines if s.startswith("PASS ")}
    survivors = [u for u in batch if u.name in names]
    return audited(survivors, history) if survivors else {}
