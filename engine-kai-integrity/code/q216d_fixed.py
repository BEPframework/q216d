"""
q216d_fixed.py — Deterministic integer-math port of the Q216D Engine v1 core
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026 — Confidential

Ports q216d_engine_v1/q216d/core/{representation,dimension,density,thruster}.py so that
every number is an integer in Q32 fixed point (value = int / 2^32). Python integers are
exact and identical on every machine, so the same seed gives a bit-identical Ψ trajectory
and the same fingerprint on Windows, Linux, Mac, Kaggle, any Python version.

Changes from engine v1 (everything else is a faithful port, same constants, same order):
  * random.random() -> seeded SplitMix64 generator (v1 is unseeded, so never reproducible)
  * math.sin/cos/exp/sqrt -> integer Taylor series / isqrt, accurate to ~1e-9
  * per-frame time t = n * 0.016 * speed computed exactly from the step counter
Self-test: python q216d_fixed.py
"""
from __future__ import annotations

import hashlib
import struct
from decimal import Decimal, getcontext
from math import isqrt, lcm

# ═══════════════════════════════════════════════════════════════ fixed-point core
FRAC = 32                    # Q32: 1.0 == 1 << 32
ONE = 1 << FRAC
HALF = ONE >> 1
G = 60                       # internal precision for transcendental functions
GONE = 1 << G

getcontext().prec = 80
_D_PI = Decimal("3.14159265358979323846264338327950288419716939937510582097494459230781640628")
_D_LN2 = Decimal(2).ln()
_D_PHI = (1 + Decimal(5).sqrt()) / 2


def _qd(d: Decimal, frac: int = FRAC) -> int:
    """Decimal -> fixed point, round half to even (exact, platform independent)."""
    return int((d * (1 << frac)).to_integral_value())


def q(s: str) -> int:
    """Fixed-point constant from a decimal string, e.g. q('0.035')."""
    return _qd(Decimal(s))


PI_G, LN2_G = _qd(_D_PI, G), _qd(_D_LN2, G)
TWO_PI_G, HALF_PI_G = 2 * PI_G, PI_G // 2
PI_Q = _qd(_D_PI)
TWO_PI_Q, FOUR_PI_Q = _qd(2 * _D_PI), _qd(4 * _D_PI)
PHI_Q = _qd(_D_PHI)


def mul(a: int, b: int) -> int:
    return (a * b + HALF) >> FRAC


def div(a: int, b: int) -> int:
    n = a << FRAC
    return (n + b // 2) // b if (n >= 0) == (b > 0) else -((-n + abs(b) // 2) // abs(b))


def _to_q(xg: int) -> int:
    return (xg + (1 << (G - FRAC - 1))) >> (G - FRAC)


def _sincos_g(x: int) -> tuple[int, int]:
    """sin, cos of a Q32 angle, returned in Q60."""
    r = (x << (G - FRAC)) % TWO_PI_G
    k = (r + HALF_PI_G // 2) // HALF_PI_G          # nearest multiple of pi/2
    r -= k * HALF_PI_G                              # r in [-pi/4, pi/4]
    r2 = (r * r) >> G
    s, term, n = r, r, 1
    while term:
        term = -((term * r2) >> G) // ((2 * n) * (2 * n + 1)); s += term; n += 1
    c, term, n = GONE, GONE, 1
    while term:
        term = -((term * r2) >> G) // ((2 * n - 1) * (2 * n)); c += term; n += 1
    k %= 4
    return ((s, c, -s, -c)[k], (c, -s, -c, s)[k])


def fsin(x: int) -> int: return _to_q(_sincos_g(x)[0])
def fcos(x: int) -> int: return _to_q(_sincos_g(x)[1])


def fexp(x: int) -> int:
    xg = x << (G - FRAC)
    n = xg // LN2_G
    r = xg - n * LN2_G                              # r in [0, ln2)
    s, term, i = GONE, GONE, 1
    while term:
        term = ((term * r) >> G) // i; s += term; i += 1
    s = s << n if n >= 0 else s >> -n
    return _to_q(s)


def fsqrt(x: int) -> int:
    return isqrt(x << FRAC) if x > 0 else 0


def fmod(x: int, m: int) -> int:
    return x % m                                    # Python: result has sign of m (>= 0 here)


# ═══════════════════════════════════════════════════════════════ deterministic RNG
class SplitMix64:
    """Tiny, standard, fully specified PRNG. random() returns a Q32 uniform in [0, 1)."""
    MASK = (1 << 64) - 1

    def __init__(self, seed: int):
        self.s = seed & self.MASK

    def next64(self) -> int:
        self.s = (self.s + 0x9E3779B97F4A7C15) & self.MASK
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self.MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self.MASK
        return z ^ (z >> 31)

    def random(self) -> int:
        return self.next64() >> 32


def seed_from_bytes(b: bytes) -> int:
    """Derive a 64-bit engine seed from any secret (e.g. q216d_crypto dimension/user key)."""
    return int.from_bytes(hashlib.sha3_256(b"Q216D-engine-seed" + b).digest()[:8], "big")


# ═══════════════════════════════════════════════════════════════ representations (v1)
class ReprParams:
    def __init__(self, A="1.0", omega="2.0", phi="0.0", alpha="0.15", b="0.3063",
                 a_spiral="0.5", N_max=80):
        self.A, self.omega, self.phi = q(A), q(omega), q(phi)
        self.alpha, self.b, self.a_spiral, self.N_max = q(alpha), q(b), q(a_spiral), N_max

    def scaled(self, freq_mult: int) -> "ReprParams":
        p = ReprParams.__new__(ReprParams)
        p.__dict__ = dict(self.__dict__)
        p.omega = mul(self.omega, freq_mult)       # v1 behaviour (see notes: scales omega)
        return p


C = {k: q(v) for k, v in {
    "0.285": "0.285", "0.1": "0.1", "0.04": "0.04", "0.01": "0.01", "0.03": "0.03",
    "0.05": "0.05", "1.2": "1.2", "0.3": "0.3", "0.25": "0.25", "1.1": "1.1", "0.2": "0.2",
    "0.325": "0.325", "1.8": "1.8", "0.15": "0.15", "0.175": "0.175", "0.5": "0.5",
    "0.075": "0.075", "0.08": "0.08", "2.0": "2.0", "0.4": "0.4", "0.125": "0.125",
    "0.18": "0.18", "0.8": "0.8", "4.0": "4.0", "1e-9": "0.000000001",
}.items()}


def R1(t, p):
    cx = C["0.285"] + mul(mul(p.A, C["0.1"]), fsin(mul(mul(p.omega, C["0.04"]), t)))
    cy = C["0.01"] + mul(mul(p.A, C["0.01"]), fcos(mul(mul(p.omega, C["0.03"]), t)))
    zr = zi = 0
    for n in range(p.N_max):
        if mul(zr, zr) + mul(zi, zi) > 4 * ONE:
            return (n * ONE) // p.N_max
        zr, zi = mul(zr, zr) - mul(zi, zi) + cx, mul(2 * zr, zi) + cy
    return ONE


def R2(t, p): return mul(p.A, fcos(mul(p.omega, t) + p.phi))
def R3(t, p): return mul(p.A, fcos(mul(p.omega, t) + p.phi))
def R4(t, p): return mul(p.A, fsin(mul(p.omega, t) + p.phi))


def R5(t, p):
    period = div(TWO_PI_Q, max(p.alpha, C["1e-9"]))
    t_mod = fmod(t, period)
    env = fexp(-mul(mul(p.alpha, t_mod), C["0.05"]))
    return mul(mul(p.A, env), fcos(mul(p.omega, t)))


def R6(t, p):
    w = p.omega
    hx = C["1.2"] + mul(C["0.3"], fsin(mul(mul(w, t), C["0.25"])))
    hy = C["1.1"] + mul(C["0.2"], fcos(mul(mul(w, t), C["0.325"])))
    hxy = C["1.8"] + mul(C["0.15"], fsin(mul(mul(w, t), C["0.175"])))
    return max(0, hx + hy - hxy)


def R7(t, p):
    return C["0.5"] + mul(C["0.25"], fsin(mul(mul(p.omega, t), C["0.15"]) + p.phi))


def R8(t, p):
    theta = fmod(mul(mul(p.omega, t), C["0.075"]), FOUR_PI_Q)
    e = fexp(mul(p.b, theta))
    g = mul(mul(PHI_Q, mul(p.a_spiral, e)), e)
    return min(mul(g, C["0.08"]), C["2.0"])


def R9(t, p, psi_prev=0):
    wt = mul(p.omega, t)
    dyn = mul(mul(p.A, fcos(wt)), C["0.3"])
    info = C["0.5"] + mul(C["0.2"], fsin(mul(wt, C["0.2"])))
    ent = mul(C["0.4"], ONE + mul(C["0.15"], fsin(mul(wt, C["0.125"]))))
    theta = fmod(mul(wt, C["0.075"]), FOUR_PI_Q)
    geo = min(mul(mul(mul(PHI_Q, C["0.25"]), fexp(mul(C["0.18"], fmod(theta, TWO_PI_Q)))), C["0.08"]), C["0.8"])
    return min(dyn + info + ent + geo + mul(psi_prev, C["0.15"]), C["4.0"])


DISPATCH = {1: R1, 2: R2, 3: R3, 4: R4, 5: R5, 6: R6, 7: R7, 8: R8}
DYN, INFO, ENT, GEO = {3, 4, 5, 9}, {6}, {7}, {8}
ALPHA_DYN, ALPHA_INFO, ALPHA_ENT, ALPHA_GEO = q("0.30"), q("0.50"), q("0.50"), q("0.20")


def compute_signal(r, t, p, psi_prev=0):
    return R9(t, p, psi_prev) if r == 9 else DISPATCH[r](t, p)


# ═══════════════════════════════════════════════════════════════ dimension / density / thruster
PAIRS = [(1, 9), (2, 8), (3, 7), (4, 6), (5, 5), (6, 4), (7, 3), (8, 2), (9, 1)]
THETA, P_FLIP, GAMMA, DELTA_RESTORE, THETA_5 = q("0.22"), q("0.07"), q("0.40"), q("0.55"), q("0.60")
BETA, DRAIN_CAP, NOISE_K, BOOST_K, REC_K = q("0.035"), q("0.055"), q("1.8"), q("0.005"), q("0.04")
STAB_MIN, LOW_P = q("0.02"), q("0.20")
THETA5_V3, LOW_V3 = q("0.20"), q("0.07")      # calibrated from theta5_scan.py (Dec 1, 2026)
VOID, VECTOR, MIRROR = 0, 1, 2


DELTA_C = q("0.001")          # R6 compassion increment (v1 value)


class Dimension:
    def __init__(self, idx, freq_mult, params, sigma, rng, v2=True):
        # Fix 1 (v2): omega is NOT pre-scaled here; the density already passes t * freq_mult,
        # so the effective frequency is omega * omega_k exactly once (Formalization 1.2).
        self.idx, self.sigma, self.rng, self.v2 = idx, sigma, rng, v2
        self.params = params.scaled(ONE) if v2 else params.scaled(freq_mult)
        self.state = MIRROR if idx == 4 else VOID
        self.obs = "mirror"
        self.stab = q("0.85") + mul(rng.random(), q("0.15"))
        self.sig = 0
        self.flips = 0
        self.psi_prev = 0                     # v2: set each step by the density (Fix 2)
        self.compassion = 0                   # C_n = C_(n-1) + dC while R6 is active

    @property
    def active_r(self):
        return PAIRS[self.idx][1] if self.state == VECTOR else PAIRS[self.idx][0]

    def compute(self, t):
        self.sig = compute_signal(self.active_r, t, self.params, self.psi_prev)
        if self.active_r == 6:
            self.compassion += DELTA_C
        return self.sig

    def _stability_step(self, sig, ext_boost):
        drain = min(mul(abs(sig), BETA), DRAIN_CAP)
        noise = mul(mul(self.rng.random() - HALF, self.sigma), NOISE_K)
        boost = mul(ext_boost, BOOST_K)
        recovery = mul(GAMMA, self.stab - mul(self.stab, self.stab))
        self.stab = max(STAB_MIN, min(ONE, self.stab - drain + noise + boost + mul(recovery, REC_K)))

    def update_stability(self, t, ext_boost=0):
        self._stability_step(self.compute(t), ext_boost)
        if self.stab < THETA:
            p_flip = mul(P_FLIP, div(THETA - self.stab, THETA))
            if self.rng.random() < p_flip:
                self.state = VECTOR if self.state == VOID else VOID
                self.stab = min(ONE, self.stab + DELTA_RESTORE)
                self.flips += 1

    def observer_stability(self, others):
        """Fix 4 (v2): dim 5 stability is the readout of the density (Theorem 4.2):
        S_5(t) = mean of S_d(t) over the other eight dimensions. Running Definition 4.1
        on dim 5 instead drives it to the 0.02 floor (no flip, so no restoration)."""
        self.stab = (sum(d.stab for d in others) + 4) // 8

    def observe(self, app, vep, t, theta5=THETA_5, low=LOW_P):
        if app > theta5 and vep < theta5:
            self.obs = "void-obs"
        elif vep > theta5 and app < theta5:
            self.obs = "vec-obs"
        elif app < low and vep < low:
            self.obs = "mirror"
        self.compute(t)

    def contribution(self):
        r, s = self.active_r, mul(self.sig, self.stab)
        if r in DYN: return ("dyn", mul(s, ALPHA_DYN))
        if r in INFO: return ("info", mul(s, ALPHA_INFO))
        if r in ENT: return ("ent", mul(s, ALPHA_ENT))
        if r in GEO: return ("geo", mul(s, ALPHA_GEO))
        return ("base", 0)

    def trit(self):
        if self.idx == 4:
            return {"void-obs": 0, "vec-obs": 1, "mirror": 2}[self.obs]
        return 0 if self.state == VOID else 1


class Density:
    def __init__(self, level, params, sigma, rng, v2=True, theta5=THETA_5, low=LOW_P):
        self.level, self.v2, self.theta5, self.low = level, v2, theta5, low
        self.freq_mult = _qd(Decimal(1) + (level - 1) * Decimal("0.12"))
        self.dims = [Dimension(i, self.freq_mult, params, sigma, rng, v2) for i in range(9)]
        self.re = self.im = self.mag = 0
        self.terms = {"dyn": 0, "info": 0, "ent": 0, "geo": 0}

    @property
    def compassion(self):
        return sum(d.compassion for d in self.dims)

    def update(self, t, ext_boost=0):
        ts = mul(t, self.freq_mult)
        if self.v2:                                   # Fix 2: R9 recursion gets |Psi_k(t-1)|
            for d in self.dims:
                d.psi_prev = self.mag
        app = vep = 0
        for i, d in enumerate(self.dims):
            if i == 4: continue
            excess = (d.stab - THETA) >> 3           # * 1/8, exact
            if d.state == VOID: app += excess
            else: vep += excess
        self.dims[4].observe(app, vep, ts, self.theta5, self.low)
        for i, d in enumerate(self.dims):
            if i != 4:
                d.update_stability(ts, ext_boost)
        if self.v2:                                   # Fix 4
            self.dims[4].observer_stability([d for i, d in enumerate(self.dims) if i != 4])
        terms = {"dyn": 0, "info": 0, "ent": 0, "geo": 0, "base": 0}
        for d in self.dims:
            k, v = d.contribution(); terms[k] += v
        total = terms["dyn"] + terms["info"] + terms["ent"] + terms["geo"]
        phase = mul(ts, q("0.012"))
        s, c = _sincos_g(phase)
        self.re, self.im = _to_q(total * c), _to_q(total * s)  # total(Q32)*Q60 -> Q92 -> scale
        self.re, self.im = self.re >> FRAC, self.im >> FRAC
        self.mag = isqrt(self.re * self.re + self.im * self.im)
        self.terms = terms


class Thruster:
    """engine='v2' (default): all five fixes. engine='v1': exact port of engine v1."""
    DT = q("0.016")

    def __init__(self, seed: int, num_densities=12, params=None, sigma="0.12", speed="1.0",
                 engine="v3", phase_offset="0"):
        if engine not in ("v1", "v2", "v3"):
            raise ValueError("engine must be 'v1', 'v2' or 'v3'")
        self.engine, v2 = engine, engine in ("v2", "v3")
        # v3 = v2 + calibrated observer thresholds (Theta_5 = 0.20, return-to-mirror = 0.07)
        th5, low = (THETA5_V3, LOW_V3) if engine == "v3" else (THETA_5, LOW_P)
        self.rng = SplitMix64(seed)
        self.params = params or ReprParams()
        self.sigma, self.speed = q(sigma), q(speed)
        self.densities = [Density(k + 1, self.params, self.sigma, self.rng, v2, th5, low) for k in range(num_densities)]
        self.n = 0
        self.t = 0
        self.re = self.im = self.mag = 0
        self._L = lcm(*range(1, num_densities + 1))
        self.hasher = None
        self.t0 = q(phase_offset)

    def attach_hasher(self, keys) -> None:
        """Fix 3 (v2): replace v1's unkeyed SHA-256 over the last 512 |Psi| values with the
        q216d_crypto keyed, full-history, state-including trajectory fingerprint."""
        from q216d_crypto import TrajectoryHasher
        self.hasher = TrajectoryHasher(keys)

    def fingerprint(self) -> bytes:
        if self.hasher is None:
            raise RuntimeError("call attach_hasher(keys) before the first update")
        return self.hasher.finalize()

    @property
    def compassion(self):
        """Fix 5 (v2): R6 compassion accumulator C, exposed as an auxiliary output
        (Formalization 2: auxiliary output of R6, not a term of the Psi integration)."""
        return sum(d.compassion for d in self.densities)

    def update(self, ext_boost=0):
        self.n += 1
        self.t = self.t0 + self.n * mul(self.DT, self.speed)
        for d in self.densities:
            d.update(self.t, ext_boost)
        L = self._L                                        # exact harmonic weighting
        re = sum(d.re * (L // (i + 1)) for i, d in enumerate(self.densities))
        im = sum(d.im * (L // (i + 1)) for i, d in enumerate(self.densities))
        self.re, self.im = (re + L // 2) // L, (im + L // 2) // L
        self.mag = isqrt(self.re * self.re + self.im * self.im)
        if self.hasher is not None:
            self.hasher.update(*self.frame())

    def state_int(self) -> int:
        v = 0
        for d in self.densities:
            for dim in d.dims:
                v = v * 3 + dim.trit()
        return v                                            # 108 trits < 2^172: fits 216 bits

    def frame(self) -> tuple[int, int]:
        """(psi_fixed, state_bits) — feed straight into q216d_crypto.TrajectoryHasher.update."""
        return self.mag, self.state_int()


def run_fingerprint(seed: int, steps: int, engine: str = "v2") -> tuple[str, Thruster]:
    """Unkeyed reproducibility fingerprint (for cross-machine checks, not for security).
    v2 also covers the compassion output."""
    th = Thruster(seed, engine=engine)
    h = hashlib.sha3_256(b"Q216D-fixed-v1" if engine == "v1" else b"Q216D-fixed-v2")
    for _ in range(steps):
        th.update()
        h.update(struct.pack(">qqq", th.re, th.im, th.mag) + th.state_int().to_bytes(28, "big"))
        if engine == "v2":
            h.update(struct.pack(">q", th.compassion))
    return h.hexdigest(), th


def to_float(x: int) -> float:
    return x / ONE


# ═══════════════════════════════════════════════════════════════ self-test
if __name__ == "__main__":
    import math, time
    print("q216d_fixed self-test\n")

    # 1) accuracy of the integer math functions vs the float library
    worst = {"sin": 0, "cos": 0, "exp": 0, "sqrt": 0}
    for i in range(-4000, 4001):
        x = i * 0.0137
        X = _qd(Decimal(repr(x)))
        worst["sin"] = max(worst["sin"], abs(to_float(fsin(X)) - math.sin(x)))
        worst["cos"] = max(worst["cos"], abs(to_float(fcos(X)) - math.cos(x)))
        if -9 < x < 8:   # where e^x > 1e-4, so Q32 resolution is not the limit
            worst["exp"] = max(worst["exp"], abs(to_float(fexp(X)) - math.exp(x)) / math.exp(x))
        if x > 0:
            worst["sqrt"] = max(worst["sqrt"], abs(to_float(fsqrt(X)) - math.sqrt(x)))
    print("1) Integer math accuracy (worst error over 8,001 points):")
    for k, v in worst.items():
        print(f"   {k:<4} {v:.2e}{' (relative)' if k == 'exp' else ''}")

    # 2) determinism + cross-machine references
    t0 = time.time()
    v1a, _ = run_fingerprint(seed=216, steps=300, engine="v1")
    v2a, th = run_fingerprint(seed=216, steps=300, engine="v2")
    v2b, _ = run_fingerprint(seed=216, steps=300, engine="v2")
    v2c, _ = run_fingerprint(seed=217, steps=300, engine="v2")
    print(f"\n2) 300 steps x 12 densities x 9 dims ({time.time()-t0:.1f}s)")
    print(f"   v1 (exact port, seed 216): {v1a}")
    print(f"      must equal the earlier cross-machine reference f18a865a...5915d -> {v1a.startswith('f18a865a')}")
    print(f"   v2 (fixed, seed 216) run 1: {v2a}")
    print(f"   v2 (fixed, seed 216) run 2: {v2b}  -> identical = {v2a == v2b}")
    print(f"   v2 seed 217: {v2c[:32]}...  -> different = {v2a != v2c}")
    print("\n   CROSS-MACHINE CHECK (v2): on any other computer this must print exactly")
    print(f"   {v2a}")

    # 3) what the five fixes change (1,000 steps, seed 216)
    def summary(engine):
        th = Thruster(216, engine=engine)
        mags, d5 = [], []
        r9_feedback = 0
        for _ in range(1000):
            th.update()
            mags.append(to_float(th.mag))
            d5.append(to_float(th.densities[0].dims[4].stab))
            r9_feedback = max(r9_feedback, max(to_float(d.psi_prev) for D in th.densities for d in D.dims))
        w12 = to_float(th.densities[11].dims[0].params.omega) * to_float(th.densities[11].freq_mult)
        return dict(mean=sum(mags) / len(mags), peak=max(mags), w12=w12, r9=r9_feedback,
                    d5=(min(d5), max(d5)), C=to_float(th.compassion),
                    flips=sum(d.flips for D in th.densities for d in D.dims))
    a, b = summary("v1"), summary("v2")
    print("\n3) Effect of the fixes (1,000 steps, seed 216)        v1          v2")
    print(f"   Fix 1  effective omega, density 12          {a['w12']:>10.3f}  {b['w12']:>10.3f}   (formalization: 4.640)")
    print(f"   Fix 2  largest R9 feedback input |Psi_k|    {a['r9']:>10.4f}  {b['r9']:>10.4f}")
    print(f"   Fix 4  dim-5 stability range, density 1     {a['d5'][0]:.3f}-{a['d5'][1]:.3f}  {b['d5'][0]:.3f}-{b['d5'][1]:.3f}")
    print(f"   Fix 5  compassion C (auxiliary output)      {'unused':>10}  {b['C']:>10.3f}")
    print(f"          mean / peak |Psi_T|                  {a['mean']:.3f}/{a['peak']:.3f}  {b['mean']:.3f}/{b['peak']:.3f}")
    print(f"          total flips                          {a['flips']:>10}  {b['flips']:>10}")

    # 4) Fix 3: keyed, full-history fingerprint through q216d_crypto
    try:
        from q216d_crypto import UserKeys, constant_time_equal
        keys = UserKeys.from_master("alice", b"\x07" * 32)        # fixed demo secret
        def keyed(steps, k=keys):
            th = Thruster(seed_from_bytes(k.dimension_key(1, 1)), engine="v2")
            th.attach_hasher(k)
            for _ in range(steps):
                th.update()
            return th.fingerprint()
        x, y = keyed(200), keyed(200)
        z = keyed(200, UserKeys.from_master("bob", b"\x08" * 32))
        print(f"\n4) Fix 3 keyed fingerprint (v2): {x.hex()}")
        print(f"   repeatable = {constant_time_equal(x, y)}, other user differs = {x != z}")
    except ImportError:
        print("\n4) (q216d_crypto.py not found next to this file - keyed fingerprint skipped)")
