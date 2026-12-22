import Std

/- Q216D mirror-pair counts. One density, positions ignored after selection.
   The Boolean at each lane is true for VECTOR. The right lane's high
   label therefore corresponds to false. The observer contributes one R5.
   This is a model of labels, not a verification of engine source code. -/
namespace Q216D

abbrev Poles := Bool × Bool
abbrev Four (α : Type) := α × α × α × α
abbrev Assignment := Four Poles
abbrev Code := Four (Fin 3)

-- Count how often the higher-numbered label (10 - d) is selected.
def high (p : Poles) : Fin 3 :=
  match p with
  | (false, true)  => 0
  | (true, false)  => 2
  | _              => 1

def choose (k : Fin 3) : Poles :=
  if k.val = 0 then (false, true)
  else if k.val = 1 then (false, false)
  else (true, false)

theorem high_choose (k : Fin 3) : high (choose k) = k := by
  have h : k = 0 ∨ k = 1 ∨ k = 2 := by omega
  rcases h with h0 | h1 | h2 <;> subst k <;> rfl

def counts (a : Assignment) : Code :=
  (high a.1, high a.2.1, high a.2.2.1, high a.2.2.2)

def witnessFor (c : Code) : Assignment :=
  (choose c.1, choose c.2.1, choose c.2.2.1, choose c.2.2.2)

theorem counts_witness (c : Code) : counts (witnessFor c) = c := by
  simp [counts, witnessFor, high_choose]

-- A multiset is represented by the multiplicity at each label.
-- The four high counts are stored in descending label order R9..R6.
structure Bag where
  r1 : Nat
  r2 : Nat
  r3 : Nat
  r4 : Nat
  r5 : Nat
  upper : Code

def bag (merge : Bool) (c : Code) : Bag :=
  let a := 2 - c.1.val
  let b := 2 - c.2.1.val
  let d := 2 - c.2.2.1.val
  let e := 2 - c.2.2.2.val
  ⟨a, if merge then 0 else b, if merge then b+d else d, e, 1, c⟩

def output (merge : Bool) (a : Assignment) := bag merge (counts a)

theorem same_iff (merge : Bool) (a b : Assignment) :
    output merge a = output merge b ↔ counts a = counts b := by
  constructor
  · intro h
    exact congrArg Bag.upper h
  · intro h
    exact congrArg (bag merge) h

theorem merge_preserves_classes (a b : Assignment) :
    output true a = output true b ↔ output false a = output false b :=
  (same_iff true a b).trans (same_iff false a b).symm

-- Rank all four high counts in base three. Fin 81 is exactly 0..80.
def codeRank (c : Code) : Fin 81 :=
  ⟨c.1.val + 3*c.2.1.val + 9*c.2.2.1.val + 27*c.2.2.2.val, by omega⟩

def decode (n : Fin 81) : Code :=
  (⟨n.val % 3, by omega⟩, ⟨(n.val / 3) % 3, by omega⟩,
   ⟨(n.val / 9) % 3, by omega⟩, ⟨n.val / 27, by omega⟩)

theorem rank_decode (n : Fin 81) : codeRank (decode n) = n := by
  apply Fin.ext
  simp only [codeRank, decode]
  omega

theorem decode_rank (c : Code) : decode (codeRank c) = c := by
  apply Prod.ext
  · apply Fin.ext
    simp only [codeRank, decode]
    omega
  · apply Prod.ext
    · apply Fin.ext
      simp only [codeRank, decode]
      omega
    · apply Prod.ext
      · apply Fin.ext
        simp only [codeRank, decode]
        omega
      · apply Fin.ext
        simp only [codeRank, decode]
        omega

-- Explicit two-sided inverse between reachable bags and Fin 81.
abbrev Reachable (merge : Bool) := { b : Bag // ∃ a : Assignment, output merge a = b }

def indexOfBag (merge : Bool) (x : Reachable merge) : Fin 81 :=
  codeRank x.val.upper

def bagAt (merge : Bool) (n : Fin 81) : Reachable merge :=
  ⟨bag merge (decode n), witnessFor (decode n), by
    unfold output
    rw [counts_witness]⟩

theorem index_bagAt (merge : Bool) (n : Fin 81) :
    indexOfBag merge (bagAt merge n) = n := rank_decode n

theorem bagAt_index (merge : Bool) (x : Reachable merge) :
    bagAt merge (indexOfBag merge x) = x := by
  apply Subtype.ext
  change bag merge (decode (codeRank x.val.upper)) = x.val
  rw [decode_rank]
  obtain ⟨a, ha⟩ := x.property
  exact (congrArg (fun b : Bag => bag merge b.upper) ha.symm).trans ha

theorem exactly_81 (merge : Bool) :
    ∃ f : Reachable merge → Fin 81, ∃ g : Fin 81 → Reachable merge,
      (∀ x, g (f x) = x) ∧ (∀ n, f (g n) = n) :=
  ⟨indexOfBag merge, bagAt merge, bagAt_index merge, index_bagAt merge⟩

#print axioms Q216D.exactly_81
#print axioms Q216D.merge_preserves_classes
end Q216D

