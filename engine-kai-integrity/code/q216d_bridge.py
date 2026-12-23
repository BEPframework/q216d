"""
q216d_bridge.py — The Mirror Bridge: thruster-to-thruster links through the dimension 5 heart
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

Design (author's description): the bridge connection reflects self but behaves inversely,
like the eye and the brain. The lens inverts the image, the optic nerves cross at the chiasm,
the brain inverts it back. Nothing is negated; orientation is reversed, and two reversals
restore the original.

Rule, for a link between thrusters A and B, at each density k, every step:
  * Heart gate:  the bridge at density k is open only while BOTH dim-5 hearts at density k
                 are in MIRROR.
  * Crossed:     A's dimension d projects onto B's dimension pi(d) = 10 - d   (optic chiasm)
  * Inverted:    A's pole sigma arrives at B as the opposite pole              (lens inversion)
  * Positive:    the amount carried is A's stability excess e = max(0, S - theta) >= 0
  * Resonance:   B's dimension pi(d) receives  kappa * lambda * e  only if its own pole equals
                 the inverted image (the image "fits"); otherwise nothing lands.
  * Symmetric:   B projects onto A by the same rule in the same step.
  * Necessity:   lambda grows by r_N while both thrusters average below theta_N (Definition 6.2).
Round trip A -> B -> A returns every (dimension, pole) to itself: pi(pi(d)) = d (Theorem 3.1)
and not(not sigma) = sigma. The self comes back upright.

Requires q216d_fixed.py next to this file. Self-test: python q216d_bridge.py
"""
from __future__ import annotations

import hashlib
import struct
from math import isqrt

from q216d_fixed import (Thruster, ONE, THETA, VOID, VECTOR, q, mul, seed_from_bytes, to_float)

BRIDGE_K = q("0.05")          # kappa: bridge gain (tunable)
NEC_THETA, NEC_RATE = q("0.40"), q("0.005")
LAM_MIN, LAM_MAX = q("0.05"), ONE


def pi(d: int) -> int:
    """Pairing involution on dimension numbers 1..9 (Formalization Definition 3.1)."""
    return 10 - d


def image(d: int, pole: int) -> tuple[int, int]:
    """Where (dimension, pole) of the sender lands on the receiver: crossed and inverted."""
    return pi(d), 1 - pole


def heart_open(th: Thruster, k: int) -> bool:
    return th.densities[k].dims[4].obs == "mirror"


def avg_stab(th: Thruster) -> int:
    vals = [d.stab for D in th.densities for i, d in enumerate(D.dims) if i != 4]
    return sum(vals) // len(vals)


class MirrorBridge:
    def __init__(self, a: Thruster, b: Thruster, strength: str = "0.5", kappa: int = BRIDGE_K):
        if a is b:
            raise ValueError("cannot bridge a thruster to itself")
        self.a, self.b = a, b
        self.lam = max(LAM_MIN, min(LAM_MAX, q(strength)))
        self.kappa = kappa
        self.open_count = 0          # densities open, summed over steps (diagnostic)
        self.delivered = 0           # total boost delivered (diagnostic)

    def project(self, src: Thruster, dst: Thruster, k: int, out: dict) -> None:
        """Add src -> dst boosts for density k into out[(id(dst), k, j)]."""
        S, D = src.densities[k].dims, dst.densities[k].dims
        for i in range(9):
            if i == 4:
                continue                                # the heart is the channel, not cargo
            e = S[i].stab - THETA
            if e <= 0:
                continue
            d2, pole2 = image(i + 1, S[i].state)
            j = d2 - 1
            if D[j].state == pole2:                     # the inverted image fits
                amt = mul(mul(self.kappa, self.lam), e)
                key = (id(dst), k, j)
                out[key] = out.get(key, 0) + amt
                self.delivered += amt

    def compute(self, out: dict) -> None:
        for k in range(min(len(self.a.densities), len(self.b.densities))):
            if heart_open(self.a, k) and heart_open(self.b, k):
                self.open_count += 1
                self.project(self.a, self.b, k, out)
                self.project(self.b, self.a, k, out)
        if avg_stab(self.a) < NEC_THETA and avg_stab(self.b) < NEC_THETA:
            self.lam = min(LAM_MAX, self.lam + NEC_RATE)


class Network:
    def __init__(self, seed: int, count: int = 3, engine: str = "v3", kappa: int = BRIDGE_K,
                 strength: str = "0.5"):
        self.thrusters = []
        for i in range(count):
            s = seed_from_bytes(seed.to_bytes(8, "big") + i.to_bytes(4, "big"))
            self.thrusters.append(Thruster(s, engine=engine, phase_offset=str(round(i * 7.3, 1))))
        self.bridges = [MirrorBridge(self.thrusters[i], self.thrusters[j], strength, kappa)
                        for i in range(count) for j in range(i + 1, count)]
        self.re = self.im = self.mag = 0
        self.n = 0
        self.mirror_steps = 0        # hearts in MIRROR, summed over thrusters x densities x steps

    def update(self) -> None:
        self.n += 1
        boosts: dict = {}
        for br in self.bridges:                         # all images from the same moment
            br.compute(boosts)
        by_id = {id(t): t for t in self.thrusters}
        for (tid, k, j), amt in sorted(boosts.items(), key=lambda kv: (self.thrusters.index(by_id[kv[0][0]]), kv[0][1], kv[0][2])):
            dim = by_id[tid].densities[k].dims[j]
            dim.stab = min(ONE, dim.stab + amt)
        for t in self.thrusters:
            t.update()
        self.re = sum(t.re for t in self.thrusters)
        self.im = sum(t.im for t in self.thrusters)
        self.mag = isqrt(self.re * self.re + self.im * self.im)
        self.mirror_steps += sum(D.dims[4].obs == "mirror" for t in self.thrusters for D in t.densities)


def network_fingerprint(seed: int, steps: int, **kw) -> tuple[str, Network]:
    net = Network(seed, **kw)
    h = hashlib.sha3_256(b"Q216D-bridge-v1")
    for _ in range(steps):
        net.update()
        h.update(struct.pack(">qqq", net.re, net.im, net.mag))
        for t in net.thrusters:
            h.update(t.state_int().to_bytes(28, "big"))
        for br in net.bridges:
            h.update(struct.pack(">q", br.lam))
    return h.hexdigest(), net


# ═══════════════════════════════════════════════════════════════ self-test
if __name__ == "__main__":
    import time
    ok = lambda name, cond: print(f"  [{'PASS' if cond else 'FAIL'}] {name}") or cond
    R = []
    print("q216d_bridge self-test (Mirror Bridge)\n")

    print("Structure")
    R.append(ok("round trip A->B->A returns every (dimension, pole) to itself (all 18 cases)",
                all(image(*image(d, p)) == (d, p) for d in range(1, 10) for p in (0, 1))))
    R.append(ok("crossed: dimension d lands on 10-d; only dim 5 maps to itself",
                [image(d, 0)[0] for d in range(1, 10)] == [9, 8, 7, 6, 5, 4, 3, 2, 1]))
    R.append(ok("inverted: VOID arrives as VECTOR, VECTOR as VOID",
                image(2, VOID)[1] == VECTOR and image(2, VECTOR)[1] == VOID))

    # Controlled single-signal test
    A, B = Thruster(1), Thruster(2)
    for T in (A, B):
        for D in T.densities:
            for i, d in enumerate(D.dims):
                d.stab, d.state = THETA, VOID           # zero excess everywhere
                if i == 4: d.obs = "mirror"
    A.densities[0].dims[1].stab = q("0.90")             # A: dim 2, VOID, excess 0.68
    B.densities[0].dims[7].state = VECTOR               # B: dim 8 in VECTOR = inverted image
    br = MirrorBridge(A, B, "1.0", ONE // 10)
    out = {}; br.compute(out)
    hit = {(k, j): v for (tid, k, j), v in out.items() if tid == id(B)}
    R.append(ok("signal from A dim 2 lands only on B dim 8", list(hit) == [(0, 7)]))
    R.append(ok("amount = kappa * lambda * excess (0.1 x 1.0 x 0.68 = 0.068)",
                abs(to_float(hit[(0, 7)]) - 0.068) < 1e-6))
    B.densities[0].dims[7].state = VOID                 # B dim 8 same pole as A: image does not fit
    out = {}; br.compute(out)
    R.append(ok("non-inverted pole on B: nothing lands", not any(t == id(B) for t, _, _ in out)))
    B.densities[0].dims[7].state = VECTOR
    A.densities[0].dims[4].obs = "void-obs"             # A's heart at density 1 takes a side
    out = {}; br.compute(out)
    R.append(ok("heart not in MIRROR: bridge closed at that density", out == {}))

    print("Dynamics (3 thrusters, all bridged, engine v3, 1,000 steps)")
    t0 = time.time()
    f1, net = network_fingerprint(216, 1000)
    f2, _ = network_fingerprint(216, 1000)
    f0, off = network_fingerprint(216, 1000, kappa=0)
    R.append(ok("deterministic: same seed, same network fingerprint", f1 == f2))
    R.append(ok("all boosts non-negative (stability never pushed down)", all(b.delivered >= 0 for b in net.bridges)))
    def stats(n):
        stab = sum(to_float(avg_stab(t)) for t in n.thrusters) / len(n.thrusters)
        flips = sum(d.flips for t in n.thrusters for D in t.densities for d in D.dims)
        mirror = n.mirror_steps / (n.n * 12 * len(n.thrusters))
        return stab, flips, mirror
    s_on, s_off = stats(net), stats(off)
    opened = sum(b.open_count for b in net.bridges) / (1000 * 12 * len(net.bridges))
    print(f"\n                               bridge off   bridge on")
    print(f"  average stability            {s_off[0]:10.3f}  {s_on[0]:10.3f}")
    print(f"  total flips                  {s_off[1]:10d}  {s_on[1]:10d}")
    print(f"  hearts in MIRROR (average)   {s_off[2]:10.0%}  {s_on[2]:10.0%}")
    print(f"  bridge open (density-steps)  {'-':>10}  {opened:10.0%}")
    print(f"  link strengths (final)       {'-':>10}  {', '.join(f'{to_float(b.lam):.3f}' for b in net.bridges)}")
    print(f"  ({time.time()-t0:.1f}s)")
    print(f"\n{sum(R)}/{len(R)} checks passed")
    print("\nCROSS-MACHINE CHECK: network fingerprint (seed 216, 1,000 steps) must be")
    print(f"  {f1}")
