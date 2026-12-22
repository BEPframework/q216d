import Mirror

/- A word has one digit per pair. A digit is the number of high labels.
   The binomial coefficient is defined by Pascal recursion, with no Mathlib. -/
namespace Q216D.General

abbrev Word := List (Fin 3)

def words : Nat → List Word
  | 0 => [[]]
  | n+1 => (words n).map (List.cons 0) ++
           (words n).map (List.cons 1) ++ (words n).map (List.cons 2)

def mark : Word → Nat
  | [] => 0
  | x :: xs => if x.val = 1 then mark xs + 1 else mark xs

def tally (m : Nat) : List Word → Nat
  | [] => 0
  | w :: ws => (if mark w = m then 1 else 0) + tally m ws

theorem tally_append (m : Nat) (xs ys : List Word) :
    tally m (xs ++ ys) = tally m xs + tally m ys := by
  induction xs with
  | nil => simp [tally]
  | cons x xs ih => simp [tally, ih, Nat.add_assoc]

theorem outer (m : Nat) (d : Fin 3) (hd : d.val ≠ 1) (xs : List Word) :
    tally m (xs.map (List.cons d)) = tally m xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [tally, mark, hd, ih]

theorem middle_zero (xs : List Word) :
    tally 0 (xs.map (List.cons 1)) = 0 := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [tally, mark, ih]

theorem middle_succ (m : Nat) (xs : List Word) :
    tally (m+1) (xs.map (List.cons 1)) = tally m xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [tally, mark, ih]

def binom : Nat → Nat → Nat
  | _, 0 => 1
  | 0, _+1 => 0
  | n+1, m+1 => binom n m + binom n (m+1)

theorem binom_above (n m : Nat) (h : n < m) : binom n m = 0 := by
  induction n generalizing m with
  | zero =>
    cases m with
    | zero => omega
    | succ m => rfl
  | succ n ih =>
    cases m with
    | zero => omega
    | succ m =>
      rw [binom, ih m (by omega), ih (m+1) (by omega)]

theorem count_mixed (n m : Nat) :
    tally m (words n) = binom n m * 2 ^ (n-m) := by
  induction n generalizing m with
  | zero =>
    cases m with
    | zero => rfl
    | succ m => simp [tally, words, mark, binom]
  | succ n ih =>
    rw [words, tally_append, tally_append, outer m 0 (by decide), outer m 2 (by decide)]
    cases m with
    | zero =>
      rw [middle_zero, ih 0]
      simp only [binom, Nat.sub_zero, Nat.pow_succ]
      omega
    | succ m =>
      rw [middle_succ, ih (m+1), ih m, binom, Nat.succ_sub_succ_eq_sub, Nat.add_mul]
      by_cases h : m < n
      · have e : n - m = (n - (m+1)) + 1 := by omega
        rw [e, Nat.pow_succ, ← Nat.mul_assoc, ← Nat.mul_assoc (binom n (m+1))]
        omega
      · rw [binom_above n (m+1) (by omega)]
        simp

-- Number of labeled assignments encoded by a word, computed by
-- multiplying the number of local choices at each position.
def ways : Word → Nat
  | [] => 1
  | d :: w => (if d.val = 1 then 2 else 1) * ways w

theorem ways_eq (w : Word) : ways w = 2 ^ mark w := by
  induction w with
  | nil => rfl
  | cons d w ih =>
    by_cases h : d.val = 1
    · simp [ways, mark, h, ih, Nat.pow_succ, Nat.mul_comm]
    · simp [ways, mark, h, ih]

#print axioms Q216D.General.count_mixed
#print axioms Q216D.General.ways_eq
end Q216D.General

