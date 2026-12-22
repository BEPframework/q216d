import Std

/- Draft. Values are imported as literals. This does not formalize the engine,
   the recurrence of clock phases or the iid probability argument. -/
namespace Q216D.Swing

def endpoints : List (Nat × Nat) :=
  [(91892467, 4944807590),
    (92083931, 4961522195),
    (92145213, 4965684707),
    (92004858, 4945976110),
    (92015268, 4943631337),
    (92004858, 4938849006),
    (92199103, 4960462154),
    (92119855, 4945976110),
    (92015268, 4928913681),
    (92263269, 4961522193),
    (91950543, 4913086013),
    (91868183, 4899051058)]

def large (p : Nat × Nat) : Prop :=
  100 * p.1 + 111 * 4294967296 < 100 * p.2

theorem gaps : ∀ p ∈ endpoints, large p := by
  unfold large
  decide +kernel

def capStep (x y : Int) : Prop :=
  y = 85899346 ∨ y ≤ x - 330712483

theorem floor_after_thirteen (s : Nat → Int) (hi : s 0 ≤ 4294967296)
    (lo : ∀ i, 85899346 ≤ s i)
    (h : ∀ i, i < 13 → capStep (s i) (s (i+1))) :
    s 13 = 85899346 := by
  have aux : ∀ i : Nat, i ≤ 13 →
      s i = 85899346 ∨ s i ≤ 4294967296 - (i : Int) * 330712483 := by
    intro i
    induction i with
    | zero => intro _; right; simpa using hi
    | succ i ih =>
      intro bound
      have a := ih (by omega)
      have b := h i (by omega)
      unfold capStep at b
      have c := lo (i+1)
      omega
  have a := aux 13 (by decide)
  have b := lo 13
  omega

theorem recurrent_jump (v : Nat → Nat)
    (visits : ∀ start : Nat, ∃ i : Nat, start ≤ i ∧ (v i, v (i+1)) ∈ endpoints) :
    ∀ start : Nat, ∃ i : Nat, start ≤ i ∧ 100 * v i + 111 * 4294967296 < 100 * v (i+1) := by
  intro start
  obtain ⟨i, hi, hp⟩ := visits start
  exact ⟨i, hi, gaps _ hp⟩

#print axioms Q216D.Swing.gaps
#print axioms Q216D.Swing.floor_after_thirteen
#print axioms Q216D.Swing.recurrent_jump
end Q216D.Swing
