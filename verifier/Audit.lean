import Lean
import Mathlib.Data.Nat.Basic

open Lean
set_option autoImplicit false
set_option maxHeartbeats 200000
set_option warningAsError true

def words (n : Nat) : Nat := 2 ^ n

open Lean.Meta

def instanceOfRF (target pattern : Expr) : MetaM Bool := withNewMCtxDepth do
  forallTelescope target fun _ goal => do
    let (args, _, body) ← forallMetaTelescope pattern
    if args.isEmpty then return false
    unless ← isDefEq body goal do return false
    for arg in args do
      if (← instantiateMVars arg).hasExprMVar then return false
    return true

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
    let mut instances := #[]
    for used in info.value.getUsedConstants do
      if let some (.thmInfo candidate) := env.find? used then
        if !(`RF).isPrefixOf used && candidate.type != info.type then
          if ← instanceOfRF info.type candidate.type then
            instances := instances.push used.toString
    IO.println ("RF:" ++ (toJson (toString nm, cs, statement, hits.qsort (· < ·), instances)).compress)
