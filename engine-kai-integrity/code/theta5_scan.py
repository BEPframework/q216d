"""Measure APP/VEP in engine v2 and replay the dim-5 observer rule for candidate Theta_5 values.
The observer state does not feed back into Psi or stability, so APP/VEP series are independent
of Theta_5 and the replay is exact."""
import statistics as st
from q216d_fixed import Thruster, THETA, VOID, to_float

SEEDS, STEPS, BURN = range(216, 222), 3000, 200
series = []   # per (seed, density): list of (app, vep)
for seed in SEEDS:
    th = Thruster(seed)
    rec = [[] for _ in th.densities]
    for n in range(STEPS):
        th.update()
        if n < BURN: continue
        for k, D in enumerate(th.densities):
            app = vep = 0.0
            for i, d in enumerate(D.dims):
                if i == 4: continue
                e = (to_float(d.stab) - to_float(THETA)) / 8
                if d.state == VOID: app += e
                else: vep += e
            rec[k].append((app, vep))
    series += rec

apps = [a for s in series for a, _ in s]; veps = [v for s in series for _, v in s]
def pct(xs, p): xs = sorted(xs); return xs[int(p / 100 * (len(xs) - 1))]
print(f"{len(SEEDS)} seeds x 12 densities x {STEPS-BURN} steps = {len(apps):,} samples (first {BURN} steps dropped)\n")
print("            min     p10     p25     p50     p75     p90     p99     max")
for name, xs in (("APP", apps), ("VEP", veps)):
    print(f"  {name}  " + "  ".join(f"{x:6.3f}" for x in [min(xs)] + [pct(xs, p) for p in (10, 25, 50, 75, 90, 99)] + [max(xs)]))
print(f"\n  APP > 0.60 (current Theta_5): {100*sum(a > 0.6 for a in apps)/len(apps):.2f}% of samples")
print(f"  both APP and VEP < 0.20 (return-to-mirror): {100*sum(a < 0.2 and v < 0.2 for a, v in zip(apps, veps))/len(apps):.1f}%")

def replay(theta, low=0.20):
    occ = {"void-obs": 0, "vec-obs": 0, "mirror": 0}; trans = 0; total = 0
    for s in series:
        obs = "mirror"
        for a, v in s:
            new = obs
            if a > theta and v < theta: new = "void-obs"
            elif v > theta and a < theta: new = "vec-obs"
            elif a < low and v < low: new = "mirror"
            trans += new != obs; obs = new; occ[obs] += 1; total += 1
    return {k: 100 * c / total for k, c in occ.items()}, trans / (total / 1000)

print("\nCandidate Theta_5 (return-to-mirror threshold kept at 0.20):")
print("  Theta_5   void-obs   vec-obs   mirror   transitions per 1,000 density-steps")
for th5 in (0.60, 0.50, 0.45, 0.40, 0.35, 0.30, 0.25, 0.22):
    occ, tr = replay(th5)
    print(f"   {th5:.2f}    {occ['void-obs']:6.1f}%   {occ['vec-obs']:6.1f}%  {occ['mirror']:6.1f}%   {tr:8.2f}")

print("\nJoint scan (Theta_5, return-to-mirror threshold):")
print("  Theta_5  low    void-obs   vec-obs   mirror   transitions/1k")
for th5 in (0.25, 0.20, 0.17, 0.15):
    for low in (0.10, 0.07, 0.05):
        if low >= th5: continue
        occ, tr = replay(th5, low)
        print(f"   {th5:.2f}   {low:.2f}   {occ['void-obs']:6.1f}%   {occ['vec-obs']:6.1f}%  {occ['mirror']:6.1f}%   {tr:7.2f}")
