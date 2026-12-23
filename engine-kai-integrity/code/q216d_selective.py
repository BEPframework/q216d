"""
q216d_selective.py — selective recomputation checker for engine v3 (December 14, 2026)
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC

Extends Oren's inverse-transition checker (circle.py, mode "circle"): for every lane whose active
representation is cheap (R2, R3, R4, R5, R7) the checker recomputes the expected signal itself, in
floating point with Python's math library (an implementation independent of the engine's fixed-point
series), turns it into the expected drain min(|signal| * 0.035, 0.055), and requires it to lie in the
drain interval inferred from the stability update. Expensive representations (R1, R6, R8, R9) keep
only the interval, mirror and circle checks.

Trusted inputs beyond Oren's: the step counter n and time offset t0 before the step (the clock), and
the default representation parameters (A = 1, omega = 2, phi = 0, alpha = 0.15).
"""
from __future__ import annotations

import math
from decimal import Decimal

FRAC = 32
U = 1 << FRAC
TOL = 16                                    # drain units of 2^-32; see the study for the measured error


def _qd(d: Decimal) -> int:
    return int((d * U).to_integral_value())


def _mul(a: int, b: int) -> int:
    return (a * b + (U >> 1)) >> FRAC


DT_SPEED = _mul(_qd(Decimal("0.016")), _qd(Decimal("1.0")))
FREQ = [_qd(Decimal(1) + k * Decimal("0.12")) for k in range(12)]
OMEGA, PHI, ALPHA = _qd(Decimal("2.0")), _qd(Decimal("0.0")), _qd(Decimal("0.15"))
TWO_PI_Q = _qd(2 * Decimal("3.14159265358979323846264338327950288419716939937510"))
PERIOD5 = ((TWO_PI_Q << FRAC) + ALPHA // 2) // ALPHA   # 2*pi / alpha in Q32, rounded as the engine's div()
CHEAP = {2, 3, 4, 5, 7}


def clock_ts(n_prev: int, t0: int, k: int) -> int:
    """Scaled time of density k during the step that follows step n_prev (exact engine arithmetic)."""
    t = t0 + (n_prev + 1) * DT_SPEED
    return _mul(t, FREQ[k])


def expected_signal(r: int, ts: int) -> float:
    x = ts / U
    w, phi = OMEGA / U, PHI / U
    if r in (2, 3):
        return math.cos(w * x + phi)
    if r == 4:
        return math.sin(w * x + phi)
    if r == 5:
        t_mod = (ts % PERIOD5) / U
        return math.exp(-(ALPHA / U) * t_mod * 0.05) * math.cos(w * x)
    if r == 7:
        return 0.5 + 0.25 * math.sin(w * x * 0.15 + phi)
    raise ValueError(r)


def expected_drain(r: int, ts: int) -> float:
    return min(abs(expected_signal(r, ts)) * 0.035, 0.055) * U


def lane_ok(r: int, ts: int, lower: int, upper: int, tol: int = TOL) -> bool:
    if r not in CHEAP:
        return True
    d = expected_drain(r, ts)
    return lower - tol <= d <= upper + tol
