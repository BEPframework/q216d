"""Reservoir study driver: pilot | cal | test. Frozen files are checked against freeze.json before anything runs.

pilot : python -B driver.py pilot --out pilot_run
cal   : Q216D_STREAM_SECRET=<calibration secret> Q216D_RESERVED_TEST_SHA256=<sha256 of test secret> python -B driver.py cal --out calibration
test  : Q216D_STREAM_SECRET=<test secret> Q216D_RESERVED_TEST_SHA256=<same> Q216D_LOCK=calibration/record.json
        Q216D_LOCK_SHA256=<sha256 of that file> python -B driver.py test --out confirmation
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time, platform
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
import tasks as Tk, reservoirs as Rv, analysis as An

HERE = Path(__file__).resolve().parent
LEN = {"pilot": (100, 400, 200), "cal": (500, 4000, 1000), "test": (500, 5000, 2000)}   # warm-up, train, evaluated rows
N_SEEDS = {"pilot": 1, "cal": 5, "test": 40}
Q_GRID = [(s, sg) for s in (1, 5, 20) for sg in ("0", "0.03", "0.12")]
ESN_GRID = [(r, a) for r in (0.5, 0.9, 1.1) for a in (0.1, 0.5, 1.0)]
ESN_ARMS = {"esn360": (360, 1.0), "esn108": (108, 1.0), "leaky360": (360, 0.3), "leaky108": (108, 0.3)}
DELAY_GRID = [5, 10, 20, 40, 80]
NLD_GRID = [(K, sc) for K in (10, 20, 40) for sc in (0.1, 0.5, 1.0)]
DRAINS = [0.01, 0.03, 0.055]
AR_GRID = [5, 10, 20]
CONVENTIONAL = ["esn360", "esn108", "leaky360", "leaky108", "delay", "nldelay", "reset"]
STRUCTURAL = ["shuffled", "switch_off", "restore_off", "both_off", "shared"]
Q_ARMS = ["full", "shuffled0", "shuffled1", "shuffled2", "switch_off", "restore_off", "both_off", "shared",
          "disconnected", "substitute"]
H = lambda b: hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- data
def data(phase, secret, i, family):
    W, TR, E = LEN[phase]; T = W + TR + E
    key = f"{secret}|{phase}|{i}"
    if family == "uniform":
        d = Tk.uniform_family(key, T); d["sub"] = Tk.uniform_family(key + "|substitute", T)["x"]
    elif family == "mg":
        d = Tk.mg_family(key, T + 25, W + TR)
        s = d["x"]; d["x"] = s[:T]; d["future"] = s
    else:
        d = Tk.parity_family(key, T)
    d["key"], d["T"], d["W"], d["TR"] = key, T, W, TR
    return d


def targets(d, family):
    T = d["T"]
    if family == "uniform":
        return {"narma10": d["y10"], "narma20": d["y20"]}
    if family == "mg":
        f = d["future"]
        return {"mg1": f[1:T + 1], "mg20": f[20:T + 20]}
    return {"parity": d["y"]}


def rows(d, task, phase):
    W, TR, T = d["W"], d["TR"], d["T"]
    h = 20 if task == "mg20" else (1 if task == "mg1" else 0)
    tr = np.arange(W, W + TR - h)                     # purge rows whose label crosses into the next split
    ev = np.arange(W + TR, T - (h if phase != "test" else 0))
    return tr, ev


# ---------------------------------------------------------------- reservoirs
def states(d, arm, cfg, family):
    x = d["x"]
    if arm in Q_ARMS or arm.startswith("cd_") or arm.startswith("cons"):
        s, sg = cfg["s"], cfg["sigma"]
        if arm == "substitute":
            F, lg = Rv.run_q216d(d["key"], d["sub"], s, sg, "full")
        elif arm.startswith("shuffled"):
            F, lg = Rv.run_q216d(d["key"], x, s, sg, "shuffled", matching_index=int(arm[-1]))
        elif arm.startswith("cd_"):
            F, lg = Rv.run_q216d(d["key"], x, s, sg, arm[3:], common_draw=True)
        elif arm.startswith("cons"):
            F, lg = Rv.run_q216d(d["key"], x, s, sg, "full", engine_salt=arm)
        else:
            F, lg = Rv.run_q216d(d["key"], x, s, sg, arm)
        return F, lg
    if arm == "reset":
        return Rv.run_scalar_reset(d["key"], x, cfg["s"], float(cfg["sigma"]), cfg["drain"]), {}
    if arm in ESN_ARMS:
        N, leak = ESN_ARMS[arm]
        return Rv.run_esn(d["key"], x, N, cfg["rho"], cfg["a"], leak), {}
    if arm == "delay":
        return Rv.run_delay(x, cfg["K"]), {}
    if arm == "nldelay":
        return Rv.run_nonlinear_delay(d["key"], x, cfg["K"], cfg["scale"]), {}
    if arm == "ar":
        return Rv.run_ar(x, cfg["p"]), {}
    raise ValueError(arm)


def score(task, pred, tgt):
    if task == "parity":
        return float(np.mean(np.sign(pred) == tgt))
    return An.nrmse(pred, tgt)


# ---------------------------------------------------------------- one job
def job(spec):
    phase, secret, i, family, arm, cfg, ridge, extras = spec
    t0 = time.process_time()
    d = data(phase, secret, i, family)
    F, logs = states(d, arm, cfg, family)
    F = F.astype(np.float64)
    x = d["x"]
    out = {"logs": logs, "scores": {}}
    for task, y in targets(d, family).items():
        tr, ev = rows(d, task, phase)
        variants = {"skip": np.column_stack([F, x])}
        if arm == "disconnected" or arm in Q_ARMS:
            variants["noskip"] = F
        for vname, X in variants.items():
            if ridge is not None and task not in ridge and "narma10" not in ridge:
                continue
            lams = An.RIDGES if ridge is None else [ridge.get(task, ridge.get("narma10"))]
            res = {}
            for lam in lams:
                pred, kept = An.fit_predict(X[tr], y[tr], X[ev], lam)
                if not np.all(np.isfinite(pred)):
                    res[str(lam)] = None; continue
                res[str(lam)] = score(task, pred, y[ev])
                if phase != "cal" and task == "narma10" and vname == "skip" and (arm == "full" or arm.startswith("cons")):
                    out["narma10_pred"] = pred.astype(np.float32).tolist()
            out["scores"][f"{task}|{vname}"] = res
        if arm == "ar" and phase != "cal":
            h = 20 if task == "mg20" else 1
            out.setdefault("persistence", {})[task] = An.nrmse(x[ev], y[ev])
    if phase != "cal" and family == "uniform" and (arm in Q_ARMS or arm in ESN_ARMS or arm == "reset") and extras.get("ipc"):
        tr, ev = rows(d, "narma10", phase)
        lam = 1e-4 if ridge is None else ridge.get("narma10", 1e-4)
        T = Tk.ipc_targets(x)
        keys = list(T)
        Y = np.column_stack([T[k] for k in keys])
        P, _ = An.fit_predict(F[tr], Y[tr], F[ev], lam)
        caps = [An.capacity(P[:, j], Y[ev, j]) for j in range(len(keys))]
        rng = np.random.default_rng(7)
        Yp = Y[:, :20].copy()
        for j in range(20):
            Yp[tr, j] = rng.permutation(Yp[tr, j])
        Pp, _ = An.fit_predict(F[tr], Yp[tr], F[ev], lam)
        floor = max(An.capacity(Pp[:, j], Yp[ev, j]) for j in range(20))
        tot = {1: 0.0, 2: 0.0, 3: 0.0}
        for k, c in zip(keys, caps):
            if c > floor:
                tot[Tk.degree(k)] += c
        out["ipc"] = dict(floor=floor, total_by_degree=tot,
                          memory_curve=[caps[keys.index(("lin", k))] for k in range(1, 41)])
        out["state"] = An.state_stats(F[tr])
        stab = F[:, :108] if arm in Q_ARMS else None
        if stab is not None:
            pr, _ = An.fit_predict(np.column_stack([stab, x])[tr], d["y10"][tr], np.column_stack([stab, x])[ev], lam)
            out["stability_only_narma10"] = An.nrmse(pr, d["y10"][ev])
    out["cpu_s"] = time.process_time() - t0
    return (i, family, arm, json.dumps(cfg, sort_keys=True)), out


def run_jobs(specs, procs):
    res = {}
    specs = sorted(specs, key=lambda s: 0 if (s[4] in Q_ARMS or s[4].startswith(("cd_", "cons"))) else 1)
    with Pool(procs) as pool:
        for k, v in pool.imap_unordered(job, specs):
            res[k] = v
    return res


def best(res, arm, family, task, cfgs, n):
    """Lowest mean evaluation NRMSE across seeds over (configuration, ridge), skip readout."""
    top = None
    for cfg in cfgs:
        ck = json.dumps(cfg, sort_keys=True)
        for lam in An.RIDGES:
            v = [res[(i, family, arm, ck)]["scores"][f"{task}|skip"].get(str(lam)) for i in range(n)]
            if any(x is None for x in v):
                continue
            m = float(np.mean(v)) if task != "parity" else -float(np.mean(v))
            if top is None or m < top[0]:
                top = (m, cfg, lam)
    return top


# ---------------------------------------------------------------- phases
def calibrate(phase, secret, procs):
    n = N_SEEDS[phase]
    conv_cfgs = {a: [dict(rho=r, a=aa) for r, aa in ESN_GRID] for a in ESN_ARMS}
    conv_cfgs["delay"] = [dict(K=K) for K in DELAY_GRID]
    conv_cfgs["nldelay"] = [dict(K=K, scale=sc) for K, sc in NLD_GRID]
    specs = [(phase, secret, i, "uniform", "full", dict(s=s, sigma=sg), None, {}) for i in range(n) for s, sg in Q_GRID]
    specs += [(phase, secret, i, "uniform", a, c, None, {}) for a, cs in conv_cfgs.items() for c in cs for i in range(n)]
    A = run_jobs(specs, procs)
    lock = {"arms": {}}
    m, cfg, lam = best(A, "full", "uniform", "narma10", [dict(s=s, sigma=sg) for s, sg in Q_GRID], n)
    lock["arms"]["full"] = dict(cfg=cfg, ridge={"narma10": lam})
    for a, cs in conv_cfgs.items():
        _, c, l = best(A, a, "uniform", "narma10", cs, n)
        lock["arms"][a] = dict(cfg=c, ridge={"narma10": l})
    qc = lock["arms"]["full"]["cfg"]
    reset_cfgs = [dict(s=qc["s"], sigma=qc["sigma"], drain=dr) for dr in DRAINS]
    B = run_jobs([(phase, secret, i, "uniform", "reset", c, None, {}) for c in reset_cfgs for i in range(n)], procs)
    A.update(B)
    _, c, l = best(A, "reset", "uniform", "narma10", reset_cfgs, n)
    lock["arms"]["reset"] = dict(cfg=c, ridge={"narma10": l})
    # ridge per secondary task for every arm, at locked configurations; AR order for Mackey-Glass
    sec = [(phase, secret, i, fam, a, lock["arms"][a]["cfg"], None, {})
           for fam in ("mg", "parity") for a in ["full"] + CONVENTIONAL for i in range(n)]
    sec += [(phase, secret, i, "mg", "ar", dict(p=p), None, {}) for p in AR_GRID for i in range(n)]
    C = run_jobs(sec, procs)
    A.update(C)
    for a in ["full"] + CONVENTIONAL:
        ck = json.dumps(lock["arms"][a]["cfg"], sort_keys=True)
        for task, fam in (("narma20", "uniform"), ("mg1", "mg"), ("mg20", "mg"), ("parity", "parity")):
            vals = {}
            for lam in An.RIDGES:
                v = [A[(i, fam, a, ck)]["scores"][f"{task}|skip"].get(str(lam)) for i in range(n)]
                if all(x is not None for x in v):
                    vals[lam] = np.mean(v) if task != "parity" else -np.mean(v)
            lock["arms"][a]["ridge"][task] = min(vals, key=vals.get)
    for task in ("mg1", "mg20"):
        top = None
        for p in AR_GRID:
            ck = json.dumps(dict(p=p), sort_keys=True)
            for lam in An.RIDGES:
                v = [A[(i, "mg", "ar", ck)]["scores"][f"{task}|skip"].get(str(lam)) for i in range(n)]
                if all(x is not None for x in v) and (top is None or np.mean(v) < top[0]):
                    top = (float(np.mean(v)), p, lam)
        lock.setdefault("ar", {})[task] = dict(p=top[1], ridge=top[2])
    cal_scores = {a: float(np.mean([A[(i, "uniform", a, json.dumps(lock["arms"][a]["cfg"], sort_keys=True))]["scores"]["narma10|skip"][str(lock["arms"][a]["ridge"]["narma10"])] for i in range(n)]))
                  for a in CONVENTIONAL}
    lock["calibration_narma10_mean"] = cal_scores
    lock["comparator"] = min(cal_scores, key=cal_scores.get)
    full_v = [A[(i, "uniform", "full", json.dumps(lock["arms"]["full"]["cfg"], sort_keys=True))]["scores"]["narma10|skip"][str(lock["arms"]["full"]["ridge"]["narma10"])] for i in range(n)]
    comp_v = [A[(i, "uniform", lock["comparator"], json.dumps(lock["arms"][lock["comparator"]]["cfg"], sort_keys=True))]["scores"]["narma10|skip"][str(lock["arms"][lock["comparator"]]["ridge"]["narma10"])] for i in range(n)]
    sd = float(np.std(np.array(comp_v) - np.array(full_v), ddof=1)) if n > 1 else float("nan")
    lock["precision_formula_n"] = (min(40, max(20, int(np.ceil((2.8 * sd / (0.10 * np.mean(comp_v))) ** 2))))
                                   if n > 1 else None)
    lock["test_seeds"] = 40
    lock["calibration_raw"] = {"|".join(map(str, k)): v["scores"] for k, v in A.items()}
    return lock


def test(phase, secret, lock, procs):
    n = N_SEEDS[phase]
    Ar = lock["arms"]; qc = Ar["full"]["cfg"]; qr = Ar["full"]["ridge"]
    specs = []
    for i in range(n):
        for a in Q_ARMS:
            specs.append((phase, secret, i, "uniform", a, qc, qr, {"ipc": a in ("full", "switch_off", "restore_off", "both_off", "shuffled0", "shared", "disconnected")}))
        for a in CONVENTIONAL:
            specs.append((phase, secret, i, "uniform", a, Ar[a]["cfg"], Ar[a]["ridge"], {"ipc": a in ESN_ARMS or a == "reset"}))
        for fam in ("mg", "parity"):
            for a in ["full", "disconnected"]:
                specs.append((phase, secret, i, fam, a, qc, Ar["full"]["ridge"], {}))
            for a in CONVENTIONAL:
                specs.append((phase, secret, i, fam, a, Ar[a]["cfg"], Ar[a]["ridge"], {}))
        for task in ("mg1", "mg20"):
            specs.append((phase, secret, i, "mg", "ar", dict(p=lock["ar"][task]["p"]), {task: lock["ar"][task]["ridge"]}, {}))
    for i in range(min(5, n)):                                  # diagnostics
        for a in ("full", "switch_off", "restore_off", "both_off"):
            specs.append((phase, secret, i, "uniform", "cd_" + a, qc, qr, {}))
    for i in range(min(3, n)):
        for salt in range(1, 5):
            specs.append((phase, secret, i, "uniform", f"cons{salt}", qc, qr, {}))
    R = run_jobs(specs, procs)
    return R


def per_seed(R, n, family, arm, cfg, task, variant, ridge):
    ck = json.dumps(cfg, sort_keys=True)
    return [R[(i, family, arm, ck)]["scores"][f"{task}|{variant}"][str(ridge)] for i in range(n)]


def summarize_test(R, lock, n):
    Ar = lock["arms"]; qc = Ar["full"]["cfg"]; lam = Ar["full"]["ridge"]["narma10"]
    S = {}
    S["full"] = per_seed(R, n, "uniform", "full", qc, "narma10", "skip", lam)
    S["fully_disconnected"] = per_seed(R, n, "uniform", "disconnected", qc, "narma10", "noskip", lam)
    S["direct_input"] = per_seed(R, n, "uniform", "disconnected", qc, "narma10", "skip", lam)
    S["substitute"] = per_seed(R, n, "uniform", "substitute", qc, "narma10", "skip", lam)
    sh = [per_seed(R, n, "uniform", f"shuffled{m}", qc, "narma10", "skip", lam) for m in range(3)]
    S["shuffled"] = list(np.mean(sh, axis=0))
    for a in ("switch_off", "restore_off", "both_off", "shared"):
        S[a] = per_seed(R, n, "uniform", a, qc, "narma10", "skip", lam)
    for a in CONVENTIONAL:
        S[a] = per_seed(R, n, "uniform", a, Ar[a]["cfg"], "narma10", "skip", Ar[a]["ridge"]["narma10"])
    if any(v is None for vals in S.values() for v in vals):
        return dict(status="FAILED: a model produced non-finite output; counted as failure", per_seed=S)
    dec = An.decide(S, lock["comparator"], CONVENTIONAL, STRUCTURAL)
    return dict(per_seed_narma10=S, decisions=dec, secondary=secondary(R, lock, n))


def secondary(R, lock, n):
    """Descriptive means only: NARMA-20, Mackey-Glass, parity, capacity, diagnostics. No decisions."""
    Ar = lock["arms"]; out = {}
    def cfg_of(a):
        return Ar["full"]["cfg"] if a in Q_ARMS else Ar[a]["cfg"]
    def rid(a, task):
        r = Ar["full"]["ridge"] if a in Q_ARMS else Ar[a]["ridge"]
        return r.get(task, r["narma10"])
    for task, fam, arms in (("narma20", "uniform", Q_ARMS + CONVENTIONAL), ("mg1", "mg", ["full", "disconnected"] + CONVENTIONAL),
                            ("mg20", "mg", ["full", "disconnected"] + CONVENTIONAL), ("parity", "parity", ["full", "disconnected"] + CONVENTIONAL)):
        out[task] = {a: float(np.mean(per_seed(R, n, fam, a, cfg_of(a), task, "skip", rid(a, task)))) for a in arms}
    for task in ("mg1", "mg20"):
        ck = dict(p=lock["ar"][task]["p"])
        vals = [R[(i, "mg", "ar", json.dumps(ck, sort_keys=True))] for i in range(n)]
        out[task]["linear_AR"] = float(np.mean([v["scores"][f"{task}|skip"][str(lock["ar"][task]["ridge"])] for v in vals]))
        out[task]["persistence"] = float(np.mean([v["persistence"][task] for v in vals]))
    cap = {}
    for k, v in R.items():
        if k[1] == "uniform" and "ipc" in v:
            cap.setdefault(k[2], []).append(v)
    out["capacity"] = {a: dict(total_by_degree={d: float(np.mean([x["ipc"]["total_by_degree"][d] for x in vs])) for d in (1, 2, 3)},
                              memory_curve=list(np.mean([x["ipc"]["memory_curve"] for x in vs], axis=0)),
                              participation_ratio=float(np.mean([x["state"]["participation_ratio"] for x in vs])),
                              rank=float(np.mean([x["state"]["rank"] for x in vs])),
                              stability_only_narma10=(float(np.mean([x["stability_only_narma10"] for x in vs])) if "stability_only_narma10" in vs[0] else None))
                       for a, vs in cap.items()}
    qc = Ar["full"]["cfg"]; lam = Ar["full"]["ridge"]["narma10"]
    nd = min(5, n)
    out["common_draw_narma10"] = {a: float(np.mean([R[(i, "uniform", "cd_" + a, json.dumps(qc, sort_keys=True))]["scores"]["narma10|skip"][str(lam)] for i in range(nd)]))
                                  for a in ("full", "switch_off", "restore_off", "both_off")}
    cons = []
    for i in range(min(3, n)):
        P = [np.array(R[(i, "uniform", "full", json.dumps(qc, sort_keys=True))]["narma10_pred"])]
        P += [np.array(R[(i, "uniform", f"cons{s}", json.dumps(qc, sort_keys=True))]["narma10_pred"]) for s in range(1, 5)]
        C = np.corrcoef(np.array(P)); cons.append(float(C[np.triu_indices(5, 1)].mean()))
    out["consistency_across_engine_seeds"] = cons
    out["engine_logs_full"] = {k: float(np.mean([R[(i, "uniform", "full", json.dumps(qc, sort_keys=True))]["logs"][k] for i in range(n)]))
                               for k in ("flip_rate", "frac_at_floor", "frac_at_ceiling", "peak_input_increment")}
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["pilot", "cal", "test"])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--procs", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    frozen = json.loads((HERE / "freeze.json").read_text())
    assert all(H((HERE / f).read_bytes()) == v for f, v in frozen.items()), "Protocol changed"
    phase = a.phase
    secret = "pilot-only" if phase == "pilot" else os.environ["Q216D_STREAM_SECRET"]
    commit = H(secret.encode())
    meta = dict(phase=phase, commitment=commit, code=frozen, python=sys.version, numpy=np.__version__,
                platform=platform.platform(), started=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    if phase != "pilot":
        assert len(secret) >= 24
        reserved = os.environ["Q216D_RESERVED_TEST_SHA256"]
        assert len(reserved) == 64 and (commit == reserved) == (phase == "test")
        meta["test_hash"] = reserved
    a.out.mkdir(parents=True, exist_ok=False)
    if phase == "test":
        lp = Path(os.environ["Q216D_LOCK"])
        assert H(lp.read_bytes()) == os.environ["Q216D_LOCK_SHA256"]
        lock = json.loads(lp.read_bytes())
        assert lock["phase"] == "cal" and lock["code"] == frozen and lock["test_hash"] == commit
        meta["lock"] = H(lp.read_bytes())
        R = test(phase, secret, lock["lock"], a.procs)
        n = N_SEEDS[phase]
        meta["result"] = summarize_test(R, lock["lock"], n)
    elif phase == "cal":
        meta["lock"] = calibrate(phase, secret, a.procs)
    else:
        lock = calibrate(phase, secret, a.procs)
        meta["lock_pilot_only"] = {k: v for k, v in lock.items() if k != "calibration_raw"}
        R = test(phase, secret, lock, a.procs)
        meta["result"] = summarize_test(R, lock, N_SEEDS[phase])
        meta["status"] = "PILOT. Execution and leakage checks only. No scientific decision."
    if phase in ("pilot", "test"):
        meta["runs"] = {"|".join(map(str, k)): {kk: vv for kk, vv in v.items() if kk != "narma10_pred"} for k, v in R.items()}
        preds = {str(k[0]): v["narma10_pred"] for k, v in R.items() if "narma10_pred" in v}
        (a.out / "narma10_full_predictions.json").write_text(json.dumps(preds))
    meta["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    b = json.dumps(meta, indent=1, default=float).encode()
    (a.out / "record.json").write_bytes(b)
    print(phase, "complete", H(b))


if __name__ == "__main__":
    main()
