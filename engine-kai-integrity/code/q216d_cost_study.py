"""
q216d_cost_study.py — does the Q216D dynamics check catch computation faults more cheaply than
recomputing?  (December 14, 2026)

One engine step (q216d_fixed.py, engine v3) turns a trusted previous state into a new one. A fault
corrupts that step; the check code is then produced by the same faulty computation, so a checksum of
the output can never notice. Detectors:
  CRC    CRC-32 of the output, computed from the corrupted output        (the "0%" reference)
  D      Q216D dynamics rule (Defs. 4.1-4.3) against the trusted previous state
  D+M    D plus a motion rule: an honest step always moves some stability value, so a state whose
         108 stabilities are all identical to the previous ones is rejected
  RE     independent recomputation from the trusted previous engine state, output compared
Faults:
  noise_off   the step runs with noise switched off
  wrong_seed  the random generator state is corrupted before the step
  wrong_pole  one pole flips illegally (stability raised as if it had flipped; observer recomputed)
  stale       the step does not run: the previous state is reported again
  observer    one dimension-5 observer value is wrong
  common      the trusted copy's generator is corrupted too (both executions share the wrong seed)
Measured: detection rate, false alarms on honest steps, time per check, state a checker must keep.
"""
import copy
import hashlib
import json
import random
import statistics
import sys
import time
import zlib

import q216d_fixed as QF
import q216d_guard_experiment as GE

SEEDS, STEPS, TRIALS = 8, 300, 1000
rng = random.Random(20261214)


def snap(th):
    return GE.snapshot(th)


def crc(frame):
    return zlib.crc32(bytes(GE.plain_bits(frame[0])) + GE.s_bytes(frame[1], frame[2]))


def check_DM(prev, new):
    return GE.check_D(prev, new) and new[1] != prev[1]


def faulty_step(th_prev, kind):
    """Return (faulty output frame, the engine object a recomputation would start from)."""
    th = copy.deepcopy(th_prev)
    trusted = th_prev
    if kind == "noise_off":
        for D in th.densities:
            for d in D.dims: d.sigma = 0
        th.update(); return snap(th), trusted
    if kind in ("wrong_seed", "common"):
        bad = rng.getrandbits(64)
        th.rng.s ^= bad
        th.update()
        if kind == "common":
            trusted = copy.deepcopy(th_prev); trusted.rng.s ^= bad
        return snap(th), trusted
    th.update(); f = snap(th)
    trits, S, mag = list(f[0]), list(f[1]), f[2]
    if kind == "stale":
        return snap(th_prev), trusted
    if kind == "wrong_pole":
        prev = snap(th_prev)
        x = rng.choice([i for i in GE.NON5 if trits[i] == prev[0][i]])
        trits[x] ^= 1; S[x] = min(QF.ONE, S[x] + GE.DELTA)
        k = x // 9; S[9 * k + 4] = (sum(S[9 * k + i] for i in range(9) if i != 4) + 4) // 8
    elif kind == "observer":
        k = rng.randrange(12); trits[9 * k + 4] = rng.choice([v for v in (0, 1, 2) if v != trits[9 * k + 4]])
    return (tuple(trits), tuple(S), mag), trusted


def recompute(trusted):
    th = copy.deepcopy(trusted); th.update(); return snap(th)


def main():
    t0 = time.time()
    checkpoints = []
    for s in range(SEEDS):
        th = QF.Thruster(GE.seed_for(f"cost/{s}"), engine="v3")
        for _ in range(5): th.update()
        for _ in range(STEPS):
            checkpoints.append(copy.deepcopy(th)); th.update()
    print(f"{len(checkpoints)} checkpoints in {time.time() - t0:.1f}s", flush=True)

    res = {"detection": {}, "false_alarms": {}, "time_us": {}, "kept_state": {}}
    # honest steps: false alarms
    fa = {"CRC": 0, "D": 0, "D+M": 0, "RE": 0}
    n_h = 0
    for th_prev in checkpoints[::2]:
        prev = snap(th_prev); th = copy.deepcopy(th_prev); th.update(); new = snap(th)
        fa["D"] += not GE.check_D(prev, new); fa["D+M"] += not check_DM(prev, new)
        fa["RE"] += recompute(th_prev) != new; n_h += 1
    res["false_alarms"] = {k: f"{v}/{n_h}" for k, v in fa.items()}
    print("false alarms", res["false_alarms"], flush=True)

    for kind in ("noise_off", "wrong_seed", "wrong_pole", "stale", "observer", "common"):
        det = {"CRC": 0, "D": 0, "D+M": 0, "RE": 0}; harmful = 0
        for _ in range(TRIALS):
            th_prev = rng.choice(checkpoints); prev = snap(th_prev)
            honest = recompute(th_prev)
            out, trusted = faulty_step(th_prev, kind)
            if out == honest: continue                       # fault happened to change nothing
            harmful += 1
            det["CRC"] += crc(out) != crc(out)               # the code comes from the faulty output itself
            det["D"] += not GE.check_D(prev, out)
            det["D+M"] += not check_DM(prev, out)
            det["RE"] += recompute(trusted) != out
        res["detection"][kind] = {k: round(100 * v / harmful, 2) for k, v in det.items()} | {"harmful_trials": harmful}
        print(kind, res["detection"][kind], flush=True)

    # cost per check (median of 2,000 timings each)
    sample = [rng.choice(checkpoints) for _ in range(2000)]
    pairs = []
    for th_prev in sample:
        th = copy.deepcopy(th_prev); th.update(); pairs.append((th_prev, snap(th_prev), snap(th)))

    def timeit(fn):
        ts = []
        for th_prev, prev, new in pairs:
            a = time.perf_counter(); fn(th_prev, prev, new); ts.append(time.perf_counter() - a)
        return round(statistics.median(ts) * 1e6, 1)

    res["time_us"] = {
        "one engine step (the work being checked)": timeit(lambda t, p, n: copy.deepcopy(t).update()),
        "CRC": timeit(lambda t, p, n: crc(n)),
        "D": timeit(lambda t, p, n: GE.check_D(p, n)),
        "D+M": timeit(lambda t, p, n: check_DM(p, n)),
        "RE (copy + step + compare)": timeit(lambda t, p, n: recompute(t) == n)}
    print("time per check (median, microseconds)", res["time_us"], flush=True)
    res["kept_state"] = {
        "D, D+M": "previous poles, observers and stabilities: 108 trits + 108 stabilities (about 5.5 kbit)",
        "RE": "the whole previous engine state, including generator state, clock, signals and density sums"}
    json.dump(res, open(sys.argv[1] if len(sys.argv) > 1 else "cost_study_results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
