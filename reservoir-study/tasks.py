"""Task generators for the reservoir study. All synthetic, all from a seed."""
from __future__ import annotations
import hashlib
import numpy as np


def sub_rng(*parts) -> np.random.Generator:
    h = hashlib.sha256("\x1f".join(map(str, parts)).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "big"))


def narma(u: np.ndarray, order: int) -> np.ndarray:
    """y[t+1] from u[..t]; returns y aligned so y_out[t] is the target predicted after consuming u[t]."""
    T = len(u)
    y = np.zeros(T + 1)
    for t in range(T):
        lo = max(0, t - order + 1)
        s = y[lo:t + 1].sum()
        u_lag = u[t - order + 1] if t - order + 1 >= 0 else 0.0
        if order == 10:
            y[t + 1] = 0.3 * y[t] + 0.05 * y[t] * s + 1.5 * u_lag * u[t] + 0.1
        else:
            y[t + 1] = np.tanh(0.3 * y[t] + 0.05 * y[t] * s + 1.5 * u_lag * u[t] + 0.01)
    return y[1:]


def uniform_family(key: str, T: int):
    """NARMA-10 (primary), NARMA-20, memory capacity and IPC share this input. Rejects invalid targets."""
    k = 0
    while True:
        r = sub_rng(key, "uniform", "narma-retry", k)
        u = r.uniform(0.0, 0.5, T)
        y10, y20 = narma(u, 10), narma(u, 20)
        if np.all(np.isfinite(y10)) and np.max(np.abs(y10)) <= 10 and np.all(np.isfinite(y20)):
            return dict(x=4 * u - 1, u=u, y10=y10, y20=y20, rejected=k)
        k += 1


def mackey_glass(key: str, T: int, tau=17, dt=0.1, discard=1000):
    r = sub_rng(key, "mackey-glass")
    hist = int(round(tau / dt))
    steps_per = int(round(1 / dt))
    n_total = (T + discard + 1) * steps_per
    x = np.empty(n_total + hist + 1)
    x[:hist + 1] = 1.2 + r.uniform(-0.1, 0.1, hist + 1)

    def f(xt, xlag):
        return 0.2 * xlag / (1 + xlag ** 10) - 0.1 * xt
    for i in range(hist, hist + n_total):
        xl = x[i - hist]; xl_next = x[i - hist + 1]; xl_mid = 0.5 * (xl + xl_next)
        k1 = f(x[i], xl)
        k2 = f(x[i] + 0.5 * dt * k1, xl_mid)
        k3 = f(x[i] + 0.5 * dt * k2, xl_mid)
        k4 = f(x[i] + dt * k3, xl_next)
        x[i + 1] = x[i] + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    s = x[hist::steps_per][discard:discard + T + 1]
    return s[:T]


def mg_family(key: str, T: int, train_end: int):
    s = mackey_glass(key, T + 25)
    lo, hi = s[:train_end].min(), s[:train_end].max()
    x = 2 * (s - lo) / (hi - lo) - 1
    return dict(x=x[:T], raw=s)


def parity_family(key: str, T: int):
    r = sub_rng(key, "parity")
    b = r.integers(0, 2, T)
    tgt = np.zeros(T)
    for t in range(3, T):
        tgt[t] = 1.0 if (b[t - 1] ^ b[t - 2] ^ b[t - 3]) else -1.0
    return dict(x=2.0 * b - 1, y=tgt)


def lagged(v: np.ndarray, k: int) -> np.ndarray:
    out = np.zeros_like(v)
    if k == 0:
        return v.copy()
    out[k:] = v[:-k]
    return out


def legendre(n, z):
    return {1: z, 2: (3 * z * z - 1) / 2, 3: (5 * z ** 3 - 3 * z) / 2}[n]


def ipc_targets(x: np.ndarray):
    """Normalized orthogonal (Legendre) targets on uniform x in [-1, 1] (Dambre et al. 2012 style)."""
    T = {}
    for k in range(1, 41):
        T[("lin", k)] = lagged(x, k)
    for k in range(0, 11):
        T[("sq", k)] = legendre(2, lagged(x, k))
    for i in range(0, 11):
        for j in range(i + 1, 11):
            T[("cross", i, j)] = lagged(x, i) * lagged(x, j)
    for k in range(0, 6):
        T[("cube", k)] = legendre(3, lagged(x, k))
    for i in range(0, 6):
        for j in range(0, 6):
            if i != j:
                T[("sq*lin", i, j)] = legendre(2, lagged(x, i)) * lagged(x, j)
    for i in range(0, 6):
        for j in range(i + 1, 6):
            for k in range(j + 1, 6):
                T[("triple", i, j, k)] = lagged(x, i) * lagged(x, j) * lagged(x, k)
    return T


def degree(key) -> int:
    return {"lin": 1, "sq": 2, "cross": 2, "cube": 3, "sq*lin": 3, "triple": 3}[key[0]]
