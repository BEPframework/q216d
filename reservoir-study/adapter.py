"""Driven Q216D thruster for the reservoir study (DRAFT, not frozen).

Calls the unmodified engine (q216d_fixed.py, SHA-256 b9c88e07...) and re-implements only the two
update loops it must change, in the engine's own order (signal under the old label, stability,
flip decision; observer first, observer stability last). Adapter tests require bit-for-bit
agreement with the native engine, random-generator state included, for zero and shared boosts.
"""
from __future__ import annotations
import random as _random
import q216d_fixed as Q

NONCENTRAL = [0, 1, 2, 3, 5, 6, 7, 8]
ORIGINAL_MATCH = {i: 8 - i for i in NONCENTRAL}


class DrivenDim(Q.Dimension):
    """Engine dimension with its own pairing table and ablation switches."""
    pairs = Q.PAIRS
    switching = True
    restoration = True

    @property
    def active_r(self):
        return self.pairs[self.idx][1] if self.state == Q.VECTOR else self.pairs[self.idx][0]

    def update_stability(self, t, ext_boost=0):
        self._stability_step(self.compute(t), ext_boost)
        if self.stab < Q.THETA:
            p_flip = Q.mul(Q.P_FLIP, Q.div(Q.THETA - self.stab, Q.THETA))
            if self.rng.random() < p_flip:          # draw consumed exactly as in the engine
                if self.switching:
                    self.state = Q.VECTOR if self.state == Q.VOID else Q.VOID
                if self.restoration:
                    self.stab = min(Q.ONE, self.stab + Q.DELTA_RESTORE)
                self.flips += 1


def random_matching(rng: _random.Random) -> dict:
    """Random perfect matching of the 8 noncentral lanes into reciprocal pairs, not the original."""
    while True:
        lanes = NONCENTRAL[:]
        rng.shuffle(lanes)
        m = {}
        for a, b in zip(lanes[0::2], lanes[1::2]):
            m[a], m[b] = b, a
        if m != ORIGINAL_MATCH:
            return m


def pairs_from_matching(m: dict) -> list:
    """Lane i keeps its VOID representation; its VECTOR representation is its partner's VOID one."""
    base = [p[0] for p in Q.PAIRS]
    out = []
    for i in range(9):
        out.append((base[i], base[4]) if i == 4 else (base[i], base[m[i]]))
    return out


class DrivenThruster(Q.Thruster):
    def __init__(self, seed, sigma="0.12", phase_offset="0", matching=None,
                 switching=True, restoration=True, engine="v3"):
        super().__init__(seed, sigma=sigma, phase_offset=phase_offset, engine=engine)
        pairs = Q.PAIRS if matching is None else pairs_from_matching(matching)
        for d in self.densities:
            for dim in d.dims:
                dim.__class__ = DrivenDim
                dim.pairs, dim.switching, dim.restoration = pairs, switching, restoration

    def step(self, boosts):
        """boosts: one Q32 integer per ordinary lane, 12 densities x 8 lanes (mirror lane gets none)."""
        self.n += 1
        self.t = self.t0 + self.n * Q.mul(self.DT, self.speed)
        for k, dens in enumerate(self.densities):
            _density_update(dens, self.t, boosts[8 * k: 8 * k + 8])
        L = self._L
        re = sum(d.re * (L // (i + 1)) for i, d in enumerate(self.densities))
        im = sum(d.im * (L // (i + 1)) for i, d in enumerate(self.densities))
        self.re, self.im = (re + L // 2) // L, (im + L // 2) // L
        self.mag = Q.isqrt(self.re * self.re + self.im * self.im)

    def features(self):
        """360 values: 108 stabilities, 108 signals, 96 poles, 36 observer one-hots, 12 magnitudes."""
        f = []
        for d in self.densities:
            f += [Q.to_float(x.stab) for x in d.dims]
        for d in self.densities:
            f += [Q.to_float(x.sig) for x in d.dims]
        for d in self.densities:
            f += [float(x.state == Q.VECTOR) for i, x in enumerate(d.dims) if i != 4]
        for d in self.densities:
            o = d.dims[4].obs
            f += [float(o == "void-obs"), float(o == "vec-obs"), float(o == "mirror")]
        f += [Q.to_float(d.mag) for d in self.densities]
        return f


def _density_update(self, t, lane_boosts):
    """Copy of Density.update (engine lines 293-317) with one boost per ordinary lane."""
    ts = Q.mul(t, self.freq_mult)
    if self.v2:
        for d in self.dims:
            d.psi_prev = self.mag
    app = vep = 0
    for i, d in enumerate(self.dims):
        if i == 4: continue
        excess = (d.stab - Q.THETA) >> 3
        if d.state == Q.VOID: app += excess
        else: vep += excess
    self.dims[4].observe(app, vep, ts, self.theta5, self.low)
    j = 0
    for i, d in enumerate(self.dims):
        if i != 4:
            d.update_stability(ts, lane_boosts[j]); j += 1
    if self.v2:
        self.dims[4].observer_stability([d for i, d in enumerate(self.dims) if i != 4])
    terms = {"dyn": 0, "info": 0, "ent": 0, "geo": 0, "base": 0}
    for d in self.dims:
        k, v = d.contribution(); terms[k] += v
    total = terms["dyn"] + terms["info"] + terms["ent"] + terms["geo"]
    phase = Q.mul(ts, Q.q("0.012"))
    s, c = Q._sincos_g(phase)
    self.re, self.im = Q._to_q(total * c), Q._to_q(total * s)
    self.re, self.im = self.re >> Q.FRAC, self.im >> Q.FRAC
    self.mag = Q.isqrt(self.re * self.re + self.im * self.im)
    self.terms = terms
