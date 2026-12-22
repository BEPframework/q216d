import Std

/- Conditional draft. Natural numbers model raw nonnegative totals at the
   selected phases. No assertion here about all possible engine phases. -/
namespace Q216D.Skip

def component (a t : Nat) : Nat :=
  (t*a + 134217728) / 1152921504606846976

def radiusSq (a b t : Nat) : Nat :=
  component a t * component a t + component b t * component b t

theorem component_mono (a : Nat) {u v : Nat} (h : u ≤ v) :
    component a u ≤ component a v := by
  have hmul := Nat.mul_le_mul_right a h
  unfold component
  omega

theorem radius_mono (a b : Nat) {u v : Nat} (h : u ≤ v) :
    radiusSq a b u ≤ radiusSq a b v := by
  have ha := component_mono a h
  have hb := component_mono b h
  exact Nat.add_le_add (Nat.mul_le_mul ha ha) (Nat.mul_le_mul hb hb)

-- Natural square-root contract, lower inclusive, upper exclusive.
def Reads (a b t v : Nat) : Prop :=
  v*v ≤ radiusSq a b t ∧ radiusSq a b t < (v+1)*(v+1)

def Skips (a b m : Nat) : Prop :=
  ∃ k : Nat, radiusSq a b k < m*m ∧ (m+1)*(m+1) ≤ radiusSq a b (k+1)

theorem excluded {a b m t : Nat} (gap : Skips a b m) :
    ¬ Reads a b t m := by
  obtain ⟨k, hlo, hhi⟩ := gap
  rintro ⟨hm, hn⟩
  by_cases h : t ≤ k
  · exact (Nat.not_lt_of_ge (Nat.le_trans hm (radius_mono a b h))) hlo
  · have hk : k+1 ≤ t := by omega
    exact (Nat.not_lt_of_ge (Nat.le_trans hhi (radius_mono a b hk))) hn

-- One raw output target, m = 1.0 in Q32.
-- Coefficients were obtained by evaluating the integer rotation routine.
theorem one_skipped : Skips 815250227457927244 815227000543231362 4294967296 := by
  refine ⟨4294967297, ?_⟩
  decide +kernel

-- For extreme targets, one future reading can exclude the target directly.
-- For interior targets a skipped value excludes it regardless of the total.
theorem no_constant_tail (v : Nat → Nat)
    (extreme : ∀ m start : Nat, (m < 1000000 ∨ 30064771072 ≤ m) →
      ∃ n, start ≤ n ∧ v n ≠ m)
    (interior : ∀ m start : Nat, 1000000 ≤ m → m < 30064771072 →
      ∃ n a b t : Nat, start ≤ n ∧ Reads a b t (v n) ∧ Skips a b m) :
    ¬ ∃ start m : Nat, ∀ n : Nat, start ≤ n → v n = m := by
  rintro ⟨start, m, he⟩
  by_cases h : m < 1000000 ∨ 30064771072 ≤ m
  · obtain ⟨n, hn, hne⟩ := extreme m start h
    exact hne (he n hn)
  · obtain ⟨n, a, b, t, hn, hr, gap⟩ := interior m start (by omega) (by omega)
    rw [he n hn] at hr
    exact excluded gap hr

#print axioms Q216D.Skip.one_skipped
#print axioms Q216D.Skip.no_constant_tail
end Q216D.Skip

