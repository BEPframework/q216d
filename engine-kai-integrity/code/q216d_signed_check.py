"""Closing the sign-flip blind spot in Oren's selective checker (engine v3).
Snapshot gains each dimension's signed signal, each density's (re, im, mag) and the thruster (re, im, mag).
check_signed = Oren's aligned selective check, plus:
  (1) drain consistency: the fixed-point drain of each reported signal lies in the interval the checker infers;
  (2) cheap lanes (R2-R5, R7, observer R5 included): signed value vs an independent float computation;
      range limits for the expensive lanes (R1, R6, R8 non-negative; R1 <= 1, R8 <= 2, R9 <= 4);
  (3) exact recomputation of each density's (re, im, mag) and the thruster's harmonic aggregate.
Finds that study in ../oren-studies/archives/. Writes to the current folder."""
import copy, random, time, json, statistics, collections, math, sys
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, _os.path.join(_HERE, '..', 'oren-studies', 'archives', 'Q216D_Selective_Study'))
import selective_study as SS
import q216d_fixed as Q
import q216d_selective as S
U = 2**32
mul = SS.mul
PAIRS = Q.PAIRS
L = math.lcm(*range(1, 13))

def snap_ext(t):
    return (SS.snap(t),
            tuple(tuple(d.sig for d in row.dims) for row in t.densities),
            tuple((row.re, row.im, row.mag) for row in t.densities),
            (t.re, t.im, t.mag))

def drain_intervals(old, new, seed):
    """Same draws and algebra as Oren's check(); returns per-(k, j) drain interval, or None if inconsistent."""
    draws = SS.stream(seed); out = {}
    for k, (a, b) in enumerate(zip(old, new)):
        for j in SS.idx:
            pole, s = a[j]; p, v = b[j]
            noise = mul(mul(next(draws) - U // 2, SS.fix(12)), SS.fix(18, 10))
            base = s + noise + mul(mul(SS.fix(40), s - mul(s, s)), SS.fix(4))
            raw = v - SS.REST if p != pole else v
            if raw < SS.T: next(draws)
            out[k, j] = (0 if raw == U else max(0, base - raw), SS.CAP if raw == SS.LO else min(SS.CAP, base - raw))
    return out

def classes(r):
    if r in Q.DYN: return 'dyn', Q.ALPHA_DYN
    if r in Q.INFO: return 'info', Q.ALPHA_INFO
    if r in Q.ENT: return 'ent', Q.ALPHA_ENT
    if r in Q.GEO: return 'geo', Q.ALPHA_GEO
    return 'base', 0

TOL = None  # signed-lane tolerance in Q32 units, set by calibration

def check_signed(old, new, seed, n, t0, tol=None):
    tol = TOL if tol is None else tol
    s_old = old[0]; s_new, sigs, dens, thr = new
    if not SS.check(s_old, s_new, seed, 'aligned', n, t0): return False
    iv = drain_intervals(s_old, s_new, seed)
    for k in range(12):
        ts = S.clock_ts(n, t0, k)
        terms = {'dyn': 0, 'info': 0, 'ent': 0, 'geo': 0, 'base': 0}
        for j in range(9):
            sig = sigs[k][j]
            r = 5 if j == 4 else PAIRS[j][s_old[k][j][0]]              # lane used during this step
            if j != 4:
                drain = min(mul(abs(sig), Q.BETA), Q.DRAIN_CAP)
                lo, hi = iv[k, j]
                if not lo <= drain <= hi: return False
            if r in S.CHEAP:
                if abs(sig - S.expected_signal(r, ts, True) * U) > tol: return False
            elif r in (1, 6, 8, 9) and sig < 0: return False   # R9 >= 0.3 + 0.34 - 0.3 > 0 from its terms
            elif r == 1 and sig > U: return False
            elif r == 8 and sig > 2 * U: return False
            elif r == 9 and sig > 4 * U: return False
            r_new = 5 if j == 4 else PAIRS[j][s_new[k][j][0]]          # contribution uses the post-step lane label
            name, alpha = classes(r_new)
            terms[name] += mul(mul(sig, s_new[k][j][1]), alpha) if alpha else 0
        total = terms['dyn'] + terms['info'] + terms['ent'] + terms['geo']
        sn, cs = Q._sincos_g(mul(ts, Q.q('0.012')))
        re, im = Q._to_q(total * cs) >> Q.FRAC, Q._to_q(total * sn) >> Q.FRAC
        if (re, im, math.isqrt(re * re + im * im)) != dens[k]: return False
    re = sum(dens[i][0] * (L // (i + 1)) for i in range(12)); im = sum(dens[i][1] * (L // (i + 1)) for i in range(12))
    re, im = (re + L // 2) // L, (im + L // 2) // L
    return (re, im, math.isqrt(re * re + im * im)) == thr

def inject(t, k, j, how):
    d = t.densities[k].dims[j]
    def changed(ts, d=d):
        clean = Q.Dimension.compute(d, ts)
        d.sig = -clean if how == 'sign' else clean + SS.fix(1, 1000)
        return d.sig
    d.compute = changed
    if j == 4:                                  # observer computes through observe()
        orig = d.observe
        def obs(app, vep, ts, th, lo, d=d):
            orig(app, vep, ts, th, lo); changed(ts)
        d.observe = obs

def calibrate():
    worst = 0
    for s in range(6):
        t = Q.Thruster(52000 + s, phase_offset=str(3 * s))
        for _ in range(100):
            n, t0 = t.n, t.t0; old = snap_ext(t); t.update(); new = snap_ext(t)
            for k in range(12):
                ts = S.clock_ts(n, t0, k)
                for j in range(9):
                    r = 5 if j == 4 else PAIRS[j][old[0][k][j][0]]
                    if r in S.CHEAP: worst = max(worst, abs(new[1][k][j] - S.expected_signal(r, ts, True) * U))
    return worst

def main():
    global TOL
    worst = calibrate(); TOL = max(16, 4 * math.ceil(worst))
    print('calibration: largest signed-lane error', worst, 'units; tolerance', TOL, flush=True)
    rng = random.Random(4242)
    rows = collections.defaultdict(collections.Counter); tim = collections.defaultdict(list)
    for s in range(12):
        t = Q.Thruster(91000 + s, phase_offset=str(7 * s + 3 if s < 8 else 10 ** (s - 5)))
        for step in range(150):
            old = snap_ext(t); seed = t.rng.s; n, t0 = t.n, t.t0
            copies = {}
            if s < 8:
                cheap_lanes = [(k, j) for k in range(12) for j in range(9)
                               if (5 if j == 4 else PAIRS[j][old[0][k][j][0]]) in (3, 4)]
                exp_lanes = [(k, j) for k in range(12) for j in range(9) if j != 4
                             and PAIRS[j][old[0][k][j][0]] in (1, 6, 8, 9)]
                plan = {'sign_R3_or_R4': (rng.choice(cheap_lanes), 'sign') if cheap_lanes else None,
                        'R5_observer_+0.001': ((rng.randrange(12), 4), 'bias'),
                        'sign_expensive_lane': (rng.choice(exp_lanes), 'sign') if exp_lanes else None,
                        'bias_expensive_lane': (rng.choice(exp_lanes), 'bias') if exp_lanes else None,
                        'bias_any_lane': ((rng.randrange(12), rng.choice(SS.idx)), 'bias')}
                for label, p in plan.items():
                    if p is None: continue
                    c = copy.deepcopy(t); inject(c, *p[0], p[1]); copies[label] = c
                rep = copy.deepcopy(t)
            t.update(); new = snap_ext(t)
            label = 'clean' if s < 8 else 'clean_large_clock'
            for name, fn in [('old', lambda o, x: SS.check(o[0], x[0], seed, 'aligned', n, t0)),
                             ('signed', lambda o, x: check_signed(o, x, seed, n, t0))]:
                a = time.perf_counter_ns(); ok = fn(old, new); tim[name].append(time.perf_counter_ns() - a)
                rows[label][name] += not ok
            rows[label]['trials'] += 1
            if s >= 8: continue
            a = time.perf_counter_ns(); rep.update(); tim['recompute'].append(time.perf_counter_ns() - a)
            for label, c in copies.items():
                c.update(); out = snap_ext(c)
                r = rows[label]; r['trials'] += 1
                if out == new: continue
                r['changed'] += 1; r['changed_magnitude_snapshot'] += out[0] != new[0]
                r['changed_thruster'] += out[3] != new[3]
                r['old'] += not SS.check(old[0], out[0], seed, 'aligned', n, t0)
                r['signed'] += not check_signed(old, out, seed, n, t0)
            # Output-side corruptions of the new fields only
            for label, out in [('density_re_+1', (new[0], new[1], tuple((d[0] + (i == 5), d[1], d[2]) for i, d in enumerate(new[2])), new[3])),
                               ('thruster_mag_+1', (new[0], new[1], new[2], (new[3][0], new[3][1], new[3][2] + 1))),
                               ('signal_sign_reported_wrong', (new[0], tuple(tuple(-v if (i, j) == (3, 2) else v for j, v in enumerate(row)) for i, row in enumerate(new[1])), new[2], new[3]))]:
                r = rows[label]; r['trials'] += 1; r['changed'] += 1
                r['old'] += not SS.check(old[0], out[0], seed, 'aligned', n, t0)
                r['signed'] += not check_signed(old, out, seed, n, t0)
    med = {k: statistics.median(v) / 1000 for k, v in tim.items()}
    print(json.dumps(rows, indent=1)); print('median us', med)
    json.dump(dict(tolerance_units=TOL, calibration_worst_units=worst, rows=rows, median_us=med),
              open(_os.path.join(_os.getcwd(), 'signed_check.json'), 'w'), indent=1)

if __name__ == '__main__': main()
