"""
cgl_toy.py — a small Charles–Goren–Lauter (CGL) hash on the supersingular 2-isogeny graph, with a
Q216D "VOID/VECTOR mirror walk" variant and the Gross lattice of the starting curve.
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026  TOY: small primes only.

Field: F_{p^2} = F_p[i]/(i^2 + 1), p = 3 mod 4. Elements are pairs (a, b) = a + b i.
Graph: vertices are the supersingular j-invariants; j1 -- j2 is an edge when Phi_2(j1, j2) = 0
(the classical modular polynomial of level 2). Every vertex has 3 neighbours, counted with multiplicity.
CGL walk: start at a fixed edge; at each step the 3 neighbours minus the one just left leave 2;
the message bit picks one of them (in a fixed order). The hash is the final j-invariant.
"""
from __future__ import annotations

import numpy as np

# Phi_2(X, Y) as {(i, j): coefficient of X^i Y^j}
PHI2 = {(3, 0): 1, (0, 3): 1, (2, 2): -1, (2, 1): 1488, (1, 2): 1488, (2, 0): -162000, (0, 2): -162000,
        (1, 1): 40773375, (1, 0): 8748000000, (0, 1): 8748000000, (0, 0): -157464000000000}


def phi2_int(x, y):
    return sum(c * x ** i * y ** j for (i, j), c in PHI2.items())


class Fp2:
    def __init__(self, p):
        assert p % 4 == 3
        self.p = p

    def mul(self, x, y):
        p = self.p
        return ((x[0] * y[0] - x[1] * y[1]) % p, (x[0] * y[1] + x[1] * y[0]) % p)

    def add(self, x, y):
        return ((x[0] + y[0]) % self.p, (x[1] + y[1]) % self.p)

    def const(self, c):
        return (c % self.p, 0)

    def power(self, x, n):
        r = (1, 0)
        for _ in range(n):
            r = self.mul(r, x)
        return r


def cubic_in_Y(F, X):
    """Coefficients c0..c3 (F_{p^2} pairs) of Phi_2(X, Y) as a polynomial in Y."""
    c = [(0, 0)] * 4
    for (i, j), coef in PHI2.items():
        c[j] = F.add(c[j], F.mul(F.const(coef), F.power(X, i)))
    return c


def roots_Y(F, X, A=None, B=None):
    """All roots in F_{p^2} of Phi_2(X, Y), with multiplicity, by evaluating at every field element."""
    p = F.p
    if A is None:
        A, B = np.meshgrid(np.arange(p, dtype=np.int64), np.arange(p, dtype=np.int64), indexing="ij")
        A, B = A.ravel(), B.ravel()
    c = cubic_in_Y(F, X)

    def ev(cs):                                   # Horner over all (A + B i) at once
        ra = np.full(A.shape, cs[-1][0], dtype=np.int64)
        rb = np.full(A.shape, cs[-1][1], dtype=np.int64)
        for k in range(len(cs) - 2, -1, -1):
            ra, rb = (ra * A - rb * B + cs[k][0]) % p, (ra * B + rb * A + cs[k][1]) % p
        return ra, rb

    ra, rb = ev(c)
    idx = np.nonzero((ra == 0) & (rb == 0))[0]
    d1 = [((k * c[k][0]) % p, (k * c[k][1]) % p) for k in range(1, 4)]          # derivative
    d2 = [((k * (k - 1) * c[k][0]) % p, (k * (k - 1) * c[k][1]) % p) for k in range(2, 4)]
    out = []
    for t in idx:
        y = (int(A[t]), int(B[t]))
        m = 1
        if _eval(F, d1, y) == (0, 0):
            m = 2 if _eval(F, d2, y) != (0, 0) else 3
        out += [y] * m
    return out


def _eval(F, cs, y):
    r = (0, 0)
    for co in reversed(cs):
        r = F.add(F.mul(r, y), co)
    return r


def build_graph(p):
    """Breadth-first search of the supersingular 2-isogeny graph from j = 1728 (supersingular for p = 3 mod 4)."""
    F = Fp2(p)
    A, B = np.meshgrid(np.arange(p, dtype=np.int64), np.arange(p, dtype=np.int64), indexing="ij")
    A, B = A.ravel(), B.ravel()
    start = (1728 % p, 0)
    adj = {}
    todo = [start]
    while todo:
        j = todo.pop()
        if j in adj:
            continue
        nb = roots_Y(F, j, A, B)
        adj[j] = nb
        todo += [n for n in nb if n not in adj]
    return F, adj


def expected_count(p):
    return p // 12 + {1: 0, 5: 1, 7: 1, 11: 2}[p % 12]


def cgl_hash(adj, bits, prev, cur):
    """Walk without backtracking. bits: iterable of 0/1. Returns the final j-invariant."""
    for b in bits:
        nb = list(adj[cur])
        nb.remove(prev)
        nb.sort()
        prev, cur = cur, nb[b]
    return cur


def mirror_hash(adj, bits, prev, cur):
    """Q216D VOID/VECTOR mirror walk: the VOID strand follows the bits, the VECTOR strand their complement.
    Output is the pair of endpoints."""
    return cgl_hash(adj, bits, prev, cur), cgl_hash(adj, [1 - b for b in bits], prev, cur)


# ---------------- Gross lattice of the curve j = 1728 ----------------
def gross_lattice_1728(p, bound=6):
    """B = (-1, -p): i^2 = -1, j^2 = -p, k = ij. The maximal order of E: y^2 = x^3 + x (j = 1728) is
    O0 = Z<1, i, (i + j)/2, (1 + k)/2>. Gross lattice O0^T = {2x - trd(x)} has basis 2i, i + j, k.
    Norm of a i + b j + c k is a^2 + p b^2 + p c^2. Returns the Gram matrix and successive minima."""
    basis = np.array([[2, 0, 0], [1, 1, 0], [0, 0, 1]])           # coordinates in (i, j, k)
    Q = np.diag([1, p, p])
    G = basis @ Q @ basis.T
    vecs = []
    rng = range(-bound, bound + 1)
    for x in rng:
        for y in rng:
            for z in rng:
                if (x, y, z) != (0, 0, 0):
                    v = np.array([x, y, z])
                    vecs.append((int(v @ G @ v), (x, y, z)))
    vecs.sort()
    minima, chosen = [], []
    for n, v in vecs:                                              # greedy successive minima (rank 3)
        if np.linalg.matrix_rank(np.array(chosen + [v])) > len(chosen):
            chosen.append(v)
            minima.append(n)
        if len(minima) == 3:
            break
    return G, minima
