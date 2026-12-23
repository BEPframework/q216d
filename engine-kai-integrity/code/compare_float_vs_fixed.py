"""Compare q216d_fixed (integer) against a float port of engine v1 fed the SAME random numbers.
The float port below copies v1's representation/dimension/density/thruster math line for line,
replacing only random.random() with the shared SplitMix64 stream."""
import math, hashlib
from q216d_fixed import SplitMix64, Thruster, to_float

PHI = (1 + math.sqrt(5)) / 2

class P:
    def __init__(s, fm): s.A, s.omega, s.phi, s.alpha, s.b, s.a, s.N = 1.0, 2.0 * fm, 0.0, 0.15, 0.3063, 0.5, 80

def R1(t, p):
    cx = 0.285 + p.A * 0.1 * math.sin(p.omega * 0.04 * t); cy = 0.01 + p.A * 0.01 * math.cos(p.omega * 0.03 * t)
    zr = zi = 0.0
    for n in range(p.N):
        if zr * zr + zi * zi > 4.0: return n / p.N
        zr, zi = zr * zr - zi * zi + cx, 2.0 * zr * zi + cy
    return 1.0
def R3(t, p): return p.A * math.cos(p.omega * t + p.phi)
def R4(t, p): return p.A * math.sin(p.omega * t + p.phi)
def R5(t, p):
    tm = t % (2 * math.pi / max(p.alpha, 1e-9)); return p.A * math.exp(-p.alpha * tm * 0.05) * math.cos(p.omega * t)
def R6(t, p):
    w = p.omega
    return max(0.0, 1.2 + 0.3 * math.sin(w * t * 0.25) + 1.1 + 0.2 * math.cos(w * t * 0.325) - (1.8 + 0.15 * math.sin(w * t * 0.175)))
def R7(t, p): return 0.5 + 0.25 * math.sin(p.omega * t * 0.15 + p.phi)
def R8(t, p):
    th = (p.omega * t * 0.075) % (4 * math.pi); r = p.a * math.exp(p.b * th); return min(PHI * r * math.exp(p.b * th) * 0.08, 2.0)
def R9(t, p):
    th = (p.omega * t * 0.075) % (4 * math.pi)
    return min(p.A * math.cos(p.omega * t) * 0.3 + 0.5 + 0.2 * math.sin(p.omega * t * 0.2)
               + 0.4 * (1 + 0.15 * math.sin(p.omega * t * 0.125))
               + min(PHI * 0.25 * math.exp(0.18 * (th % (2 * math.pi))) * 0.08, 0.8), 4.0)
F = {1: R1, 2: R3, 3: R3, 4: R4, 5: R5, 6: R6, 7: R7, 8: R8, 9: R9}
PAIRS = [(1, 9), (2, 8), (3, 7), (4, 6), (5, 5), (6, 4), (7, 3), (8, 2), (9, 1)]

class FloatThruster:
    def __init__(s, seed):
        s.rng = SplitMix64(seed); u = lambda: s.rng.random() / 2**32; s.u = u
        s.D = []
        for k in range(12):
            fm = 1.0 + k * 0.12
            dims = [{"st": 2 if i == 4 else 0, "obs": "mirror", "S": 0.85 + u() * 0.15, "sig": 0.0} for i in range(9)]
            s.D.append((fm, P(fm), dims))
        s.n = 0
    def ar(s, i, d): return PAIRS[i][1] if d["st"] == 1 else PAIRS[i][0]
    def update(s):
        s.n += 1; t = s.n * 0.016; re = im = 0.0
        for k, (fm, p, dims) in enumerate(s.D):
            ts = t * fm; app = vep = 0.0
            for i, d in enumerate(dims):
                if i == 4: continue
                e = (d["S"] - 0.22) * 0.125
                if d["st"] == 0: app += e
                else: vep += e
            d5 = dims[4]
            if app > 0.6 and vep < 0.6: d5["obs"] = "void-obs"
            elif vep > 0.6 and app < 0.6: d5["obs"] = "vec-obs"
            elif app < 0.2 and vep < 0.2: d5["obs"] = "mirror"
            d5["sig"] = F[5](ts, p)
            for i, d in enumerate(dims):
                if i == 4: continue
                d["sig"] = sig = F[s.ar(i, d)](ts, p)
                ds = -min(abs(sig) * 0.035, 0.055) + (s.u() - 0.5) * 0.12 * 1.8 + 0.4 * (d["S"] - d["S"] ** 2) * 0.04
                d["S"] = max(0.02, min(1.0, d["S"] + ds))
                if d["S"] < 0.22 and s.u() < 0.07 * (0.22 - d["S"]) / 0.22:
                    d["st"] = 1 - d["st"]; d["S"] = min(1.0, d["S"] + 0.55)
            tot = 0.0
            for i, d in enumerate(dims):
                r = s.ar(i, d); v = d["sig"] * d["S"]
                tot += v * (0.30 if r in (3, 4, 5, 9) else 0.5 if r in (6, 7) else 0.2 if r == 8 else 0)
            ph = ts * 0.012
            re += tot * math.cos(ph) / (k + 1); im += tot * math.sin(ph) / (k + 1)
        s.mag = math.hypot(re, im)
    def states(s):
        return "".join(str(d["st"]) for _, _, dims in s.D for i, d in enumerate(dims) if i != 4)

fx, fl = Thruster(216, engine="v1"), FloatThruster(216)
worst, diverged = 0.0, None
for step in range(1, 2001):
    fx.update(); fl.update()
    worst = max(worst, abs(to_float(fx.mag) - fl.mag))
    fx_states = "".join(str(d.state) for D in fx.densities for i, d in enumerate(D.dims) if i != 4)
    if diverged is None and fx_states != fl.states():
        diverged = step
print(f"2,000 steps, same random stream:")
print(f"  largest |Psi_T| difference integer vs float engine: {worst:.2e}")
print(f"  flip decisions identical for all steps: {diverged is None}" + ("" if diverged is None else f" (first difference at step {diverged})"))
print(f"  final |Psi_T|  integer {to_float(fx.mag):.9f}   float {fl.mag:.9f}")
