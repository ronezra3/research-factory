"""Batch-screen proof terms. Recheck survivors with the ordinary zero-axiom audit."""

from dataclasses import replace
from verifier import HEADER, render, run, verify


def accepted(pairs):
    candidates = {}
    for i, (unit, text) in enumerate(pairs):
        term = text.removeprefix("by exact ").strip()
        if not term or "RF." in term or "\n" in text or "\r" in text:
            continue
        u = replace(unit, name=f"trial{i}", proof=term, dependencies=())
        try:
            render(u)
        except ValueError:
            continue
        candidates[u.name] = u
    passed = set()
    if candidates:
        source = HEADER.read_text() + "\n"
        for u in candidates.values():
            source += "#guard_msgs (drop error, drop warning) in\n" + render(u)
        names = ", ".join("`RF." + key for key in candidates)
        source += f"""
run_cmd Lean.Elab.Command.liftTermElabM do
  let env ← getEnv
  for n in #[{names}] do
    if let some (.thmInfo _) := env.find? n then
      if (← collectAxioms n).isEmpty then
        IO.println ("PASS " ++ n.toString)
  IO.println "CHECKED"
"""
        lines = run(source, 120).splitlines()
        if not lines or lines[-1] != "CHECKED":
            raise RuntimeError("screen incomplete")
        passed = {s.removeprefix("PASS RF.") for s in lines if s.startswith("PASS RF.")}
        if passed:
            checks = verify([u for k, u in candidates.items() if k in passed], 120)
            if set(checks) != passed or any(c.dependencies for c in checks.values()):
                raise RuntimeError("audit mismatch")
    return [f"trial{i}" in passed for i in range(len(pairs))]
