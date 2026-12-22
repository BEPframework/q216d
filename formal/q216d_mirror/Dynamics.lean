import Std

/- Mathematical abstraction of v3. Q32 integers. The input contract is
   a bound on the combined change BEFORE clipping, not a stochastic model. -/
namespace Q216D.V3

def clip (x : Int) : Int :=
  if x < 85899346 then 85899346 else
  if x > 4294967296 then 4294967296 else x

def bounded (s : Int) : Prop := 85899346 ≤ s ∧ s ≤ 4294967296

theorem clip_bounds (x : Int) : bounded (clip x) := by
  unfold bounded clip
  split <;> first | omega | (split <;> omega)

theorem change_floor (drain noise recovery : Int)
    (hd : drain ≤ 236223201) (hn : -463856468 ≤ noise)
    (hr : 0 ≤ recovery) :
    -700079669 ≤ noise + recovery - drain := by omega

-- A flip is permitted only below the strict threshold. The actual
-- random decision is left unconstrained within the permitted region.
structure Step (s t : Int) (flipped : Bool) : Prop where
  input : bounded s
  transition : ∃ delta : Int, -700079669 ≤ delta ∧
    (flipped = true → clip (s + delta) < 944892805) ∧
    t = (if flipped then clip (s + delta) + 2362232013 else clip (s + delta))

theorem step_bounds {s t : Int} {b : Bool} (h : Step s t b) : bounded t := by
  obtain ⟨d, _, hgate, ht⟩ := h.transition
  have hb := clip_bounds (s + d)
  unfold bounded at hb ⊢
  cases b with
  | false => simpa [ht] using hb
  | true =>
    have hg := hgate rfl
    simp at ht
    omega

theorem flip_floor {s t : Int} (h : Step s t true) :
    2448131359 ≤ t ∧ t < 3307124818 := by
  obtain ⟨d, _, hgate, ht⟩ := h.transition
  have hb := (clip_bounds (s + d)).1
  have hg := hgate rfl
  simp at ht
  omega

theorem protected_step {s t : Int} {b : Bool}
    (h : Step s t b) (hs : 1644972474 ≤ s) :
    b = false ∧ s - 700079669 ≤ t := by
  obtain ⟨d, hd, hgate, ht⟩ := h.transition
  have upper := h.input.2
  have lower : s - 700079669 ≤ clip (s+d) := by
    unfold clip
    split <;> first | omega | (split <;> omega)
  cases b with
  | true =>
    have hg := hgate rfl
    omega
  | false =>
    constructor
    · rfl
    · simpa [ht] using lower

theorem no_flip_next_two {s t u v : Int} {b c : Bool}
    (firstStep : Step s t true) (secondStep : Step t u b)
    (thirdStep : Step u v c) :
    b = false ∧ c = false ∧ 1748051690 ≤ u ∧ 1047972021 ≤ v := by
  have lower := (flip_floor firstStep).1
  obtain ⟨hb, hu⟩ := protected_step secondStep (by omega)
  obtain ⟨hc, hv⟩ := protected_step thirdStep (by omega)
  exact ⟨hb, hc, by omega, by omega⟩

-- Eight ordinary stabilities after their updates, rounded half up.
def observerMean (a b c d e f g h : Int) : Int :=
  (a + b + c + d + e + f + g + h + 4) / 8

theorem observer_bounds {a b c d e f g h : Int}
    (ha : bounded a) (hb : bounded b) (hc : bounded c) (hd : bounded d)
    (he : bounded e) (hf : bounded f) (hg : bounded g) (hh : bounded h) :
    bounded (observerMean a b c d e f g h) := by
  unfold observerMean
  unfold bounded at *
  omega

inductive Label where
  | void | vector | mirror

def observe (old : Label) (a b : Int) : Label :=
  if a > 858993459 ∧ b < 858993459 then .void else
  if b > 858993459 ∧ a < 858993459 then .vector else
  if a < 300647711 ∧ b < 300647711 then .mirror else old

theorem retain_at_high_boundary (old : Label) (a b : Int)
    (heq : a = 858993459 ∨ b = 858993459) : observe old a b = old := by
  unfold observe
  rw [if_neg (by omega), if_neg (by omega), if_neg (by omega)]

#print axioms Q216D.V3.no_flip_next_two
#print axioms Q216D.V3.observer_bounds
#print axioms Q216D.V3.retain_at_high_boundary
end Q216D.V3


