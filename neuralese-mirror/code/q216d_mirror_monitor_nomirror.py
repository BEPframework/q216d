# CONTROL added 2026-12-22 after review: the original monitor with the invert-and-mirror step removed (flip = identity).
"""
q216d_mirror_monitor.py — the Q216D mirror as an integrity monitor, with controls
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

CLAIM UNDER TEST
  Two redundant views of one stored message, VOID and VECTOR (VECTOR stored inverted and mirrored, flipped back
  before comparison), are compared density by density. A fault in one view is caught by the mirror, and the Q216D
  layout (12 densities x 2 poles = 24 groups of 8 dimensions) both catches faults confined to a density better
  than layouts without it and names the density that failed.

MESSAGE
  Objects: 6 attributes x 8 values. A fixed seeded encoder writes each object as 192 values in (0, 1): one thruster,
  12 densities x 8 dimensions x 2 poles. Each view carries its own Gaussian noise, sd 0.12.

DETECTORS (each a score on d = VOID - flipped-back VECTOR; threshold set so 0.5% of fault-free trials are flagged)
  q216d_groups     max over the 24 Q216D groups of the RMS of d   (the mirror, per density and pole)
  pressure         max over the 24 Q216D groups of |mean of d|    (dim-5-style sums)
  global           RMS of d over all 192 values                    (no layout)
  random_groups    the q216d_groups score over a random partition into 24 groups of 8 (20 partitions)
  coordinate       max |d| over single values                      (finest grain)
  combined         the larger of q216d_groups and coordinate, each scaled by its own fault-free 99.5% level (added Dec 9)

FAULTS (in one view unless stated)
  F1 whole_swap         the whole view shows another object's message
  F2 density_swap       one density's 16 values (both poles) show another object's values
  F3 group_scramble     one group of 8 values is shuffled (its mean, its pressure, is unchanged)
  F4 all_scramble       every group of 8 is shuffled (all pressures unchanged)
  F5 scattered          16 values spread at random across the thruster show another object's values
  F6 drift              the whole view drifts by +0.04
  F7 common_mode        BOTH views show another object (no detector can see this; a sanity check)

MEASURES (5 seeds, 20,000 trials per fault)
  detection rate at 0.5% false alarms, for every detector and fault
  localization: for F2 and F3, how often the highest-scoring group is the faulted density
PASS RULE (fixed before running): q216d_groups beats global AND the best of the 20 random partitions on detection
  for F2 and F3 on at least 4 of 5 seeds.
"""
import json, sys
import numpy as np

NG, GW, SD, FAR, NT = 24, 8, 0.12, 0.005, 20000
SEEDS = [1, 2, 3, 4, 5]
SCALE = {}

def encoder(seed):
    W = np.random.default_rng(seed).normal(0, 0.9, (48, 192))
    return lambda o: 1 / (1 + np.exp(-(np.eye(8)[o].reshape(len(o), -1) - 0.125) @ W))

def flip(v): return v
def _unused(v):
    g = v.reshape(len(v), NG, GW)
    return (1 - g[..., ::-1]).reshape(len(v), -1)

def scores(d, parts):
    g = d.reshape(len(d), NG, GW)
    s = {"q216d_groups": np.sqrt((g ** 2).mean(-1)).max(1),
         "pressure": np.abs(g.mean(-1)).max(1),
         "global": np.sqrt((d ** 2).mean(1)),
         "coordinate": np.abs(d).max(1)}
    for i, p in enumerate(parts):
        s[f"random_{i}"] = np.sqrt((d[:, p].reshape(len(d), NG, GW) ** 2).mean(-1)).max(1)
    if SCALE: s["combined"] = np.maximum(s["q216d_groups"] / SCALE["q216d_groups"], s["coordinate"] / SCALE["coordinate"])
    return s

def run(seed):
    rng = np.random.default_rng(seed); enc = encoder(seed)
    parts = [rng.permutation(192) for _ in range(20)]
    objs = rng.integers(0, 8, (NT, 6)); other = rng.integers(0, 8, (NT, 6))
    m, m2 = enc(objs), enc(other)
    noise = lambda: rng.normal(0, SD, m.shape)
    def observe(void_true, vec_true):
        void = void_true + noise()
        stored = flip(vec_true + noise())
        return void - flip(stored)                       # VOID minus flipped-back VECTOR
    SCALE.clear(); SCALE.update({k: np.quantile(v, 1 - FAR) for k, v in scores(observe(m, m), parts).items()})
    clean = scores(observe(m, m), parts)                 # fresh fault-free draws, now including the combined score
    thr = {k: np.quantile(v, 1 - FAR) for k, v in clean.items()}
    rows = np.arange(NT); dens = rng.integers(0, 12, NT); grp = rng.integers(0, NG, NT)
    faults = {}
    faults["F1_whole_swap"] = (m2, None)
    v = m.copy(); idx = np.stack([dens * GW + j for j in range(GW)] + [(12 + dens) * GW + j for j in range(GW)], 1)
    v[rows[:, None], idx] = m2[rows[:, None], idx]; faults["F2_density_swap"] = (v, dens)
    v = m.copy().reshape(NT, NG, GW); perm = np.argsort(rng.random((NT, GW)), 1)
    v[rows, grp] = v[rows, grp][rows[:, None], perm]; faults["F3_group_scramble"] = (v.reshape(NT, -1), grp % 12)
    v = m.copy().reshape(NT, NG, GW); perm = np.argsort(rng.random((NT, NG, GW)), 2)
    faults["F4_all_scramble"] = (np.take_along_axis(v, perm, 2).reshape(NT, -1), None)
    v = m.copy(); sc = np.argsort(rng.random((NT, 192)), 1)[:, :16]; v[rows[:, None], sc] = m2[rows[:, None], sc]
    faults["F5_scattered"] = (v, None)
    faults["F6_drift"] = (m + 0.04, None)
    out = {"thresholds": {k: float(t) for k, t in thr.items() if not k.startswith("random_")}}
    for name, (faulty, where) in faults.items():
        s = scores(observe(faulty, m), parts)          # the fault sits in the VOID view; VECTOR is healthy
        det = {k: float((s[k] > thr[k]).mean()) for k in s}
        r = {k: det[k] for k in ("q216d_groups", "pressure", "global", "coordinate", "combined")}
        rnd = [det[f"random_{i}"] for i in range(20)]
        r["random_groups_mean"], r["random_groups_best"] = float(np.mean(rnd)), float(np.max(rnd))
        if where is not None:
            d = observe(faulty, m).reshape(NT, NG, GW)
            top = np.sqrt((d ** 2).mean(-1)).argmax(1) % 12
            r["q216d_localization"] = float((top == where).mean())
        out[name] = r
    d = observe(m2, m2); s = scores(d, parts)
    out["F7_common_mode"] = {k: float((s[k] > thr[k]).mean()) for k in ("q216d_groups", "pressure", "global", "coordinate")}
    return out

res = {s: run(s) for s in SEEDS}
summary = {}
for f in res[1]:
    if f == "thresholds": continue
    summary[f] = {k: float(np.mean([res[s][f][k] for s in SEEDS])) for k in res[1][f]}
wins = {f: int(sum(res[s][f]["q216d_groups"] > max(res[s][f]["global"], res[s][f]["random_groups_best"]) for s in SEEDS))
        for f in ("F2_density_swap", "F3_group_scramble")}
for f, r in summary.items():
    print(f"{f:20}", "  ".join(f"{k} {v:.3f}" for k, v in r.items()))
print("q216d_groups beats global and best random partition, seeds won:", wins,
      "->", "PASS" if all(w >= 4 for w in wins.values()) else "FAIL")
json.dump(dict(seeds=SEEDS, noise_sd=SD, false_alarm=FAR, trials=NT, runs=res, summary=summary, wins_of_5=wins),
          open("q216d_monitor_nomirror_results.json", "w"), indent=1)
