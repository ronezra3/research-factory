import Lean
import Mathlib.Data.Nat.Basic

open Lean
set_option autoImplicit false
set_option maxHeartbeats 200000
set_option warningAsError true

-- Build only the requested slice of the library index, once per batch.
def auditRF (names : Array Name) : MetaM Unit := do
  let env ← getEnv
  let mut index : Std.HashMap Expr (Array String) := {}
  for nm in names do
    let some (.thmInfo info) := env.find? nm | throwError "expected theorem"
    index := index.insert info.type #[]
  for (name, decl) in env.constants do
    if decl.isTheorem && !(`RF).isPrefixOf name then
      if let some hits := index[decl.type]? then
        index := index.insert decl.type (hits.push name.toString)
  for nm in names do
    let some (.thmInfo info) := env.find? nm | throwError "expected theorem"
    let axioms ← collectAxioms nm
    unless axioms.isEmpty do throwError "unapproved axiom"
    let cs := info.value.getUsedConstants.map toString
    let statement := toString (← PrettyPrinter.ppExpr info.type)
    let hits := index[info.type]?.getD #[]
    IO.println ("RF:" ++ (toJson (toString nm, cs, statement, hits.qsort (· < ·))).compress)
