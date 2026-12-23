"""Extension of Oren's control study: is the mirror monitor's behaviour explained by its 75/25 blend?
Adds plain (non-Q216D) blend monitors: |0.75 z + 0.25 EMA_a(z)| for single EMAs, calibrated exactly like
Oren's monitors (max clean score over the same 80 calibration runs), then scored on his 96 test seeds and
his 64-episode 5% confinement-time mismatch arm. Finds monitor.py in ../oren-studies/archives/. Writes to the current folder."""
import sys, json, math
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_OUT = _os.getcwd(); _ARC = _os.path.join(_HERE, '..', 'oren-studies', 'archives', 'Q216D_Control_Integrity')
_sys.path.insert(0, _ARC); _os.chdir(_ARC)   # monitor.py reads its settings from its own folder
import numpy as np
import monitor as m

ALPHAS = {'blend_fast': 0.5, 'blend_mid': 0.1, 'blend_slow': 0.02}
ORIG = ['innovation', 'ema', 'mirror', 'shuffled', 'fixed']

def run_episode(s, seed, fault, observer_cls):
    zs = []
    class Rec(observer_cls):
        def observe(self, y):
            z = super().observe(y); zs.append(z); return z
    m.Observer = Rec
    data, start, _ = m.simulate_one(s, seed, fault)
    z = np.array(zs)
    out = {k: data[:, m.names.index(k)] for k in ORIG}
    for name, a in ALPHAS.items():
        e = np.zeros_like(z); acc = None
        for i, v in enumerate(z):
            acc = v if acc is None else acc + a * (v - acc); e[i] = acc
        out[name] = np.abs(0.75 * z + 0.25 * e)
    return out, start

class Base(m.Observer): pass
class Offset(m.Observer):
    def advance(self, u, tau, d): super().advance(u, 1.05 * tau, d)

keys = ORIG + list(ALPHAS)
# Calibration: same 80 clean runs as monitor.py
cal = {k: [] for k in keys}
for j, s in enumerate(m.SC):
    for i in range(10):
        out, _ = run_episode(s, 1000 + 100 * j + i, 'clean', Base)
        for k in keys: cal[k].append(out[k].max())
thr = {k: max(v) for k, v in cal.items()}

# Primary test: same 96 seeds per fault
res = {f: {k: [0, 0, 0] for k in keys} for f in m.faults}  # [post-onset alarms, by 1 s, early]
delays = {f: {k: [] for k in keys} for f in m.faults}
for j, s in enumerate(m.SC):
    for i in range(12):
        seed = 2831 + 67 * j + i
        for f in m.faults:
            out, start = run_episode(s, seed, f, Base)
            for k in keys:
                al = np.flatnonzero(out[k] > thr[k])
                if len(al):
                    d = int(al[0] - start)
                    if d < 0: res[f][k][2] += 1
                    else:
                        res[f][k][0] += 1; res[f][k][1] += d <= 50; delays[f][k].append(d * 0.02)

# Mismatch arm: same 64 clean confirmation seeds, observer tau +5%
mis = {k: 0 for k in keys}
for j, s in enumerate(m.SC):
    for i in range(8):
        out, _ = run_episode(s, 9731 + 103 * j + i, 'clean', Offset)
        for k in keys: mis[k] += int((out[k] > thr[k]).any())

print('thresholds', {k: round(v, 3) for k, v in thr.items()})
print('\nmonitor      ' + ' '.join(f'{f[:12]:>16}' for f in m.faults[1:]) + '   clean  mismatch_FA')
for k in keys:
    cells = []
    for f in m.faults[1:]:
        p, b, e = res[f][k]
        med = np.median(delays[f][k]) if delays[f][k] else float('nan')
        cells.append(f'{p:>3}/{b:>2} {med:4.2f}s')
    print(f'{k:12} ' + ' '.join(f'{c:>16}' for c in cells) + f'   {res["clean"][k][0]+res["clean"][k][2]:>5}  {mis[k]:>4}/64')
json.dump(dict(thresholds=thr, primary=res, mismatch=mis), open(_os.path.join(_OUT, 'blend_test.json'), 'w'), indent=2)
