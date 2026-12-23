"""Adapter fidelity tests: the driven engine must match the native engine bit for bit."""
import random, sys, hashlib
import q216d_fixed as Q
from adapter import DrivenThruster, random_matching, pairs_from_matching, ORIGINAL_MATCH

def snapshot(t):
    return (t.n, t.t, t.re, t.im, t.mag, t.rng.s, t.state_int(),
            tuple((x.stab, x.sig, x.state, x.obs, x.flips) for d in t.densities for x in d.dims))

def run_pair(seed, steps, boost, phase="0", sigma="0.12"):
    a = Q.Thruster(seed, sigma=sigma, phase_offset=phase)
    b = DrivenThruster(seed, sigma=sigma, phase_offset=phase)
    for n in range(steps):
        a.update(boost)
        b.step([boost] * 96)
        if snapshot(a) != snapshot(b):
            return n
    return None

fails = 0
for seed, boost, phase, sigma in [(216, 0, "0", "0.12"), (7, 0, "3.25", "0.12"), (11, 0, "0", "0"),
                                  (216, Q.q("0.4"), "0", "0.12"), (99, Q.q("2.0"), "1.5", "0.03"),
                                  (5, Q.q("20"), "0", "0.12")]:
    bad = run_pair(seed, 400, boost, phase, sigma)
    print(f"seed {seed:3d} boost {Q.to_float(boost):5.1f} phase {phase:4s} sigma {sigma:4s}: "
          + ("identical for 400 steps" if bad is None else f"DIFFERS at step {bad}"))
    fails += bad is not None

# native fingerprint still holds (engine untouched)
fp, _ = Q.run_fingerprint(216, 300, "v2")
print("native fingerprint", fp[:8], "...", fp[-6:], "(expected 81d011b7 ... 0c2aec)")
fails += not (fp.startswith("81d011b7") and fp.endswith("0c2aec"))

# matchings are reciprocal, keep the centre, and are never the original
rng = random.Random(1)
for _ in range(200):
    m = random_matching(rng)
    assert m != ORIGINAL_MATCH and all(m[m[i]] == i and m[i] != i for i in m) and 4 not in m
    p = pairs_from_matching(m)
    assert p[4] == (5, 5) and sorted(x[0] for x in p) == list(range(1, 10))
print("200 random matchings: reciprocal, centre kept, original excluded")

# ablations run and differ from full as expected
for kw in [dict(switching=False), dict(restoration=False), dict(switching=False, restoration=False)]:
    t = DrivenThruster(216, **kw)
    for _ in range(300): t.step([Q.q("0.5")] * 96)
    flips = sum(x.flips for d in t.densities for x in d.dims)
    poles = sum(x.state == Q.VECTOR for d in t.densities for i, x in enumerate(d.dims) if i != 4)
    print(kw, "flip events", flips, "VECTOR poles now", poles)
print("FAILURES:", fails)
sys.exit(1 if fails else 0)
