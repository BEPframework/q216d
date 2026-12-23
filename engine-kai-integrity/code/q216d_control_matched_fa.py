"""Equal-false-alarm comparison under randomized model error (extension of Oren's control study).
Each episode gives the monitor's model its own random error: confinement time x U(0.93,1.07),
actuator lag x U(0.8,1.2), assumed sensor noise x U(0.8,1.25). The plant itself is unchanged.
Thresholds: per monitor, the quantile of clean calibration-episode maxima giving a target
episode false-alarm rate (5% and 1%). Evaluation on fresh seeds and fresh model errors.
Finds monitor.py in ../oren-studies/archives/. Writes to the current folder."""
import json, random
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_OUT = _os.getcwd(); _ARC = _os.path.join(_HERE, '..', 'oren-studies', 'archives', 'Q216D_Control_Integrity')
_sys.path.insert(0, _ARC); _os.chdir(_ARC)   # monitor.py reads its settings from its own folder
import numpy as np
import monitor as m

ALPHAS = {'blend_fast': 0.5, 'blend_mid': 0.1, 'blend_slow': 0.02}
ORIG = ['innovation', 'ema', 'cusum', 'mirror', 'shuffled', 'fixed']
KEYS = ORIG + list(ALPHAS)
BASE = m.Observer

def errors(seed):
    r = random.Random(777000 + seed)
    return r.uniform(.93, 1.07), r.uniform(.8, 1.2), r.uniform(.8, 1.25)

def episode(s, seed, fault):
    ft, fl, fn = errors(seed)
    zs = []
    class Wrong(BASE):
        def __init__(self, c):
            super().__init__(dict(c, lag=c['lag'] * fl, noise=c['noise'] * fn))
        def advance(self, u, tau, d):
            super().advance(u, tau * ft, d)
        def observe(self, y):
            z = super().observe(y); zs.append(z); return z
    m.Observer = Wrong
    data, start, _ = m.simulate_one(s, seed, fault)
    z = np.array(zs)
    out = {k: data[:, m.names.index(k)] for k in ORIG}
    for name, a in ALPHAS.items():
        e = np.empty_like(z); acc = None
        for i, v in enumerate(z):
            acc = v if acc is None else acc + a * (v - acc); e[i] = acc
        out[name] = np.abs(0.75 * z + 0.25 * e)
    return out, start

# Calibration: 8 scenarios x 25 clean episodes
cal = {k: [] for k in KEYS}
for j, s in enumerate(m.SC):
    for i in range(25):
        out, _ = episode(s, 50000 + 100 * j + i, 'clean')
        for k in KEYS: cal[k].append(float(out[k].max()))
levels = {'5pct': 0.95, '1pct': 0.99}
thr = {L: {k: float(np.quantile(cal[k], q)) for k in KEYS} for L, q in levels.items()}

# Evaluation: 8 scenarios x 16 seeds x 5 fault types, fresh model errors
res = {L: {f: {k: dict(post=0, by1s=0, early=0, delays=[]) for k in KEYS} for f in m.faults} for L in levels}
n = 0
for j, s in enumerate(m.SC):
    for i in range(16):
        seed = 60000 + 100 * j + i
        for f in m.faults:
            out, start = episode(s, seed, f)
            for L in levels:
                for k in KEYS:
                    al = np.flatnonzero(out[k] > thr[L][k])
                    if not len(al): continue
                    d = int(al[0] - start); r = res[L][f][k]
                    if f == 'clean' or d < 0: r['early'] += 1
                    else:
                        r['post'] += 1; r['by1s'] += d <= 50; r['delays'].append(d * .02)
        n += 1
print('episodes per fault', n)
for L in levels:
    print(f'\n=== target episode false-alarm rate {L} ===')
    print(f'{"monitor":12} {"clean FA":>9}' + ''.join(f'{f:>22}' for f in m.faults[1:]))
    for k in KEYS:
        row = f'{k:12} {res[L]["clean"][k]["early"]:>5}/{n:<3}'
        for f in m.faults[1:]:
            r = res[L][f][k]; med = np.median(r['delays']) if r['delays'] else float('nan')
            row += f'   {r["post"]:>3}/{r["by1s"]:>3} {med:4.2f}s e{r["early"]:<2}'
        print(row)
for L in levels:
    for f in m.faults:
        for k in KEYS:
            d = res[L][f][k]['delays']; res[L][f][k]['median_delay_s'] = float(np.median(d)) if d else None
            del res[L][f][k]['delays']
json.dump(dict(model_error='tau x U(.93,1.07), lag x U(.8,1.2), noise x U(.8,1.25)', episodes_per_fault=n,
               thresholds=thr, results=res), open(_os.path.join(_OUT, 'matched_fa.json'), 'w'), indent=1)
