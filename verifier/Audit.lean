import Lean
import Mathlib.Data.Nat.Basic

open Lean
set_option autoImplicit false
set_option maxHeartbeats 200000
set_option warningAsError true

def auditRF (nm : Name) : MetaM Unit := do
  let some (.thmInfo info) := (← getEnv).find? nm | throwError "expected theorem"
  let axioms ← collectAxioms nm
  unless axioms.isEmpty do throwError "unapproved axiom"
  let cs := info.value.getUsedConstants.map toString
  let statement := toString (← PrettyPrinter.ppExpr info.type)
  IO.println ("RF:" ++ (toJson (toString nm, cs, statement)).compress)
