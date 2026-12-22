import Std

/- Draft for Lean 4.24.0. The numerical bridge to default v3 is in Study.md.
   All magnitudes in this file are nonnegative Q32 integers.
   This file does not formalize the transcendental routines or the PRNG. -/
namespace Q216D.Feedback

def gain (m : Nat) : Nat :=
  (644245094 * m + 2147483648) / 4294967296

def signal (base m : Nat) : Nat :=
  min (base + gain m) 17179869184

theorem gain_bound {m : Nat} (hm : m ≤ 30064771072) :
    gain m ≤ 4509715658 := by
  unfold gain
  omega

-- At a common clock tick, rounding can add less than one raw unit.
-- This inequality concerns the direct feedback term alone.
theorem gain_sensitivity {x y : Nat} (h : x ≤ y) :
    gain x ≤ gain y ∧ 20 * gain y ≤ 20 * gain x + 3 * (y-x) + 19 := by
  unfold gain
  omega

theorem inactive_cap {base m : Nat} (hb : base ≤ 6826604498)
    (hm : m ≤ 30064771072) :
    signal base m = base + gain m ∧
    base + gain m ≤ 11336320156 ∧ base + gain m < 17179869184 := by
  have h := gain_bound hm
  unfold signal
  exact ⟨Nat.min_eq_left (by omega), by omega, by omega⟩

-- The five inputs bound absolute contributions grouped by mirror pair,
-- with the central observer last. The old and new labels may differ.
theorem total_bound {a b c d e : Nat}
    (ha : a ≤ 2 * 3400896047) (hb : b ≤ 2 * 1717986918)
    (hc : c ≤ 2 * 2147483648) (hd : d ≤ 2 * 2469606195)
    (he : e ≤ 1288490189) :
    a+b+c+d+e ≤ 20760435805 := by omega

-- x and y are the absolute rotated components. m is the floor of their norm.
theorem norm_bound {x y m : Nat}
    (hx : x ≤ 20760435806) (hy : y ≤ 20760435806)
    (hs : m*m ≤ x*x + y*y) : m < 30064771072 := by
  have ax := Nat.mul_le_mul hx hx
  have ay := Nat.mul_le_mul hy hy
  by_cases lo : 30064771072 ≤ m
  · have am := Nat.mul_le_mul lo lo
    omega
  · omega

-- Conditional induction. The component bounds are the engine-side contract.
theorem bounded_run (m x y : Nat → Nat)
    (initial : m 0 = 0)
    (step : ∀ n, m n ≤ 30064771072 →
      x n ≤ 20760435806 ∧ y n ≤ 20760435806 ∧
      m (n+1) * m (n+1) ≤ x n * x n + y n * y n) :
    ∀ n, m n ≤ 30064771072 := by
  intro n
  induction n with
  | zero => omega
  | succ n ih =>
    obtain ⟨hx, hy, hs⟩ := step n ih
    exact Nat.le_of_lt (norm_bound hx hy hs)

-- The forcing term is evaluated even when a lane does not select R9.
-- No claim here that the actual density magnitude must oscillate.
theorem probe_gap {mh ml : Nat} (hl : ml ≤ 30064771072) :
    signal 1661413560 ml + 465637592 ≤ signal 6636766810 mh := by
  have h := gain_bound hl
  have hlow : signal 1661413560 ml ≤ 1661413560 + gain ml :=
    Nat.min_le_left _ _
  have hhigh : 6636766810 ≤ signal 6636766810 mh := by
    unfold signal
    rw [Nat.min_def]
    split <;> omega
  omega

def EventuallyFixed (v : Nat → Nat) : Prop :=
  ∃ start value, ∀ n, start ≤ n → v n = value

theorem probe_not_fixed (b m : Nat → Nat)
    (bounded : ∀ n, m n ≤ 30064771072)
    (recurs : ∀ n, ∃ i j, n ≤ i ∧ n ≤ j ∧ b i = 6636766810 ∧ b j = 1661413560) :
    ¬ EventuallyFixed (fun n => signal (b n) (m n)) := by
  rintro ⟨start, value, h⟩
  obtain ⟨i,j,hi,hj,bi,bj⟩ := recurs start
  have u : signal (b i) (m i) = value := h i hi
  have v : signal (b j) (m j) = value := h j hj
  rw [bi] at u
  rw [bj] at v
  have gap := probe_gap (mh := m i) (bounded j)
  omega

#print axioms Q216D.Feedback.inactive_cap
#print axioms Q216D.Feedback.gain_sensitivity
#print axioms Q216D.Feedback.total_bound
#print axioms Q216D.Feedback.bounded_run
#print axioms Q216D.Feedback.probe_not_fixed
end Q216D.Feedback

