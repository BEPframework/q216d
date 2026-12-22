import Mirror

/- Extensions to Mirror.lean (Claude, December 14, 2026).
   1. The 256 assignments: an explicit list with no repeats that contains every assignment.
   2. Fibre sizes: the code c is reached by exactly 2^(number of mixed pairs in c) assignments,
      where a pair is mixed when its high count is 1 (one low label and one high label).
   3. The resulting distribution over the 81 codes: 16 codes reached once, 32 twice,
      24 four times, 8 eight times, 1 sixteen times. All proofs are kernel computations (decide). -/
namespace Q216D

def allPoles : List Poles := [(false, false), (false, true), (true, false), (true, true)]

def allAssign : List Assignment :=
  allPoles.flatMap fun p => allPoles.flatMap fun q => allPoles.flatMap fun r =>
    allPoles.map fun s => (p, q, r, s)

theorem mem_allPoles (p : Poles) : p ∈ allPoles := by
  obtain ⟨a, b⟩ := p
  cases a <;> cases b <;> decide

theorem mem_allAssign (a : Assignment) : a ∈ allAssign := by
  obtain ⟨p, q, r, s⟩ := a
  simp only [allAssign, List.mem_flatMap, List.mem_map]
  exact ⟨p, mem_allPoles p, q, mem_allPoles q, r, mem_allPoles r, s, mem_allPoles s, rfl⟩

theorem allAssign_length : allAssign.length = 256 := by decide +kernel

theorem allAssign_nodup : allAssign.Nodup := by decide +kernel

def allFin3 : List (Fin 3) := [0, 1, 2]

theorem mem_allFin3 (k : Fin 3) : k ∈ allFin3 := by
  have h : k = 0 ∨ k = 1 ∨ k = 2 := by omega
  rcases h with h | h | h <;> subst h <;> decide

def allCodes : List Code :=
  allFin3.flatMap fun p => allFin3.flatMap fun q => allFin3.flatMap fun r =>
    allFin3.map fun s => (p, q, r, s)

theorem allCodes_length : allCodes.length = 81 := by decide +kernel

theorem allCodes_nodup : allCodes.Nodup := by decide +kernel

theorem mem_allCodes (c : Code) : c ∈ allCodes := by
  obtain ⟨p, q, r, s⟩ := c
  simp only [allCodes, List.mem_flatMap, List.mem_map]
  exact ⟨p, mem_allFin3 p, q, mem_allFin3 q, r, mem_allFin3 r, s, mem_allFin3 s, rfl⟩

def mixed (c : Code) : Nat :=
  [c.1, c.2.1, c.2.2.1, c.2.2.2].countP (fun k => k.val = 1)

def fibre (c : Code) : Nat := (allAssign.filter (fun a => decide (counts a = c))).length

theorem fibre_size : ∀ c ∈ allCodes, fibre c = 2 ^ mixed c := by decide +kernel

theorem distribution :
    (allCodes.map fibre).count 1 = 16 ∧ (allCodes.map fibre).count 2 = 32 ∧
    (allCodes.map fibre).count 4 = 24 ∧ (allCodes.map fibre).count 8 = 8 ∧
    (allCodes.map fibre).count 16 = 1 := by decide +kernel

theorem fibres_sum : ((allCodes.map fibre).sum) = 256 := by decide +kernel

#print axioms Q216D.fibre_size
#print axioms Q216D.distribution
#print axioms Q216D.mem_allAssign
end Q216D
