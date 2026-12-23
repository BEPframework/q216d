"""Reservoirs: driven Q216D arms, scalar reset, echo state networks, delay lines. Each returns a state matrix."""
from __future__ import annotations
import hashlib, random as _random
import numpy as np
import q216d_fixed as Q
from adapter import DrivenThruster, random_matching
from tasks import sub_rng


class CommonDraw:
    """Random numbers indexed by (step, density, lane, role), so ablations share draws (diagnostic variant)."""
    def __init__(self, key):
        self.key = key; self.where = (0, 0, 0); self.role = 0

    def set(self, n, k, i):
        self.where = (n, k, i); self.role = 0

    def random(self):
        h = hashlib.blake2b(f"{self.key}|{self.where}|{self.role}".encode(), digest_size=8).digest()
        self.role += 1
        return int.from_bytes(h, "big") >> 32


def lane_weights(key):
    r = sub_rng(key, "lane-weights")
    return r.choice([-1.0, 1.0], 96) * r.uniform(0.5, 1.0, 96)


def phase_offset(key):
    r = sub_rng(key, "phase-offset")
    return f"{r.uniform(0, 1000):.4f}"


def run_q216d(key, x, s, sigma, arm="full", matching_index=0, common_draw=False, engine_salt=""):
    """arm: full | shuffled | switch_off | restore_off | both_off | shared | disconnected.
    x: the driving series (for 'substitute' pass the substitute series). Returns (T, 360) float32 plus logs."""
    seed = int.from_bytes(hashlib.sha256(f"{key}|engine{engine_salt}".encode()).digest()[:8], "big")
    kw = {}
    if arm == "shuffled":
        kw["matching"] = random_matching(_random.Random(f"{key}|matching|{matching_index}"))
    if arm in ("switch_off", "both_off"):
        kw["switching"] = False
    if arm in ("restore_off", "both_off"):
        kw["restoration"] = False
    t = DrivenThruster(seed, sigma=sigma, phase_offset=phase_offset(key), **kw)
    cd = CommonDraw(key) if common_draw else None
    w = lane_weights(key)
    T = len(x)
    F = np.empty((T, 360), dtype=np.float32)
    clip_lo = clip_hi = 0
    for n in range(T):
        if arm == "disconnected":
            b = [0] * 96
        elif arm == "shared":
            v = Q.q(f"{s * x[n]:.12f}")
            b = [v] * 96
        else:
            b = [Q.q(f"{s * wi * x[n]:.12f}") for wi in w]
        if cd is not None:
            _step_common(t, b, cd)
        else:
            t.step(b)
        F[n] = t.features()
        st = F[n, :108]
        clip_lo += int(np.sum(st <= Q.to_float(Q.STAB_MIN) + 1e-12)); clip_hi += int(np.sum(st >= 1 - 1e-12))
    flips = sum(d2.flips for d in t.densities for d2 in d.dims)
    logs = dict(flip_rate=flips / (96 * T), frac_at_floor=clip_lo / (108 * T), frac_at_ceiling=clip_hi / (108 * T),
                peak_input_increment=0.005 * s * (1.0 if arm == "shared" else float(np.max(np.abs(w)))) * float(np.max(np.abs(x))))
    return F, logs


def _step_common(t, boosts, cd):
    from adapter import _density_update
    t.n += 1
    t.t = t.t0 + t.n * Q.mul(t.DT, t.speed)
    for k, dens in enumerate(t.densities):
        for i, dim in enumerate(dens.dims):
            dim.rng = _Bound(cd, t.n, k, i)
        _density_update(dens, t.t, boosts[8 * k: 8 * k + 8])
    L = t._L
    re = sum(d.re * (L // (i + 1)) for i, d in enumerate(t.densities))
    im = sum(d.im * (L // (i + 1)) for i, d in enumerate(t.densities))
    t.re, t.im = (re + L // 2) // L, (im + L // 2) // L
    t.mag = Q.isqrt(t.re * t.re + t.im * t.im)


class _Bound:
    def __init__(self, cd, n, k, i):
        self.cd, self.n, self.k, self.i, self.role = cd, n, k, i, 0

    def random(self):
        self.cd.where, self.cd.role = (self.n, self.k, self.i), self.role
        self.role += 1
        return self.cd.random()


def run_scalar_reset(key, x, s, sigma, drain):
    """96 driven scalar units + 12 observers (density means). Same bounds, recovery, threshold and +0.55 reset."""
    r = sub_rng(key, "scalar-reset")
    w = lane_weights(key)
    st = 0.85 + 0.15 * r.random(96)
    T = len(x); F = np.empty((T, 108), dtype=np.float32)
    for n in range(T):
        noise = (r.random(96) - 0.5) * sigma * 1.8
        rec = 0.40 * (st - st * st) * 0.04
        st = np.clip(st - drain + noise + 0.005 * s * w * x[n] + rec, 0.02, 1.0)
        low = st < 0.22
        p = 0.07 * (0.22 - st) / 0.22
        hit = low & (r.random(96) < p)
        st = np.where(hit, np.minimum(1.0, st + 0.55), st)
        F[n, :96] = st
        F[n, 96:] = st.reshape(12, 8).mean(axis=1)
    return F


def run_esn(key, x, N, rho, a, leak):
    r = sub_rng(key, "esn", N, rho, a, leak)
    W = r.normal(0, 1, (N, N)) * (r.random((N, N)) < 0.10)
    ev = np.max(np.abs(np.linalg.eigvals(W)))
    W = W * (rho / ev) if ev > 0 else W
    win = r.uniform(-a, a, N); b = r.uniform(-0.2, 0.2, N)
    h = np.zeros(N); T = len(x); F = np.empty((T, N), dtype=np.float32)
    for n in range(T):
        h = (1 - leak) * h + leak * np.tanh(W @ h + win * x[n] + b)
        F[n] = h
    return F


def run_delay(x, K):
    T = len(x); F = np.zeros((T, K), dtype=np.float32)
    for k in range(K):
        F[k:, k] = x[:T - k]
    return F


def run_nonlinear_delay(key, x, K, scale):
    r = sub_rng(key, "nldelay", K, scale)
    D = run_delay(x, K).astype(np.float64)
    P = r.normal(0, scale / np.sqrt(K), (K, 360)); b = r.uniform(-0.5, 0.5, 360)
    return np.tanh(D @ P + b).astype(np.float32)


def run_ar(x, p):
    return run_delay(x, p)
