"""gf2.py — rank of a 0/1 matrix over GF(2), rows packed into uint64 words."""
import numpy as np


def rank_gf2(M) -> int:
    M = (np.asarray(M) % 2).astype(np.uint8)
    n_rows, n_cols = M.shape
    pad = (-n_cols) % 64
    if pad:
        M = np.hstack([M, np.zeros((n_rows, pad), dtype=np.uint8)])
    W = np.packbits(M, axis=1, bitorder="little").view(np.uint64)      # (rows, words)
    r = 0
    for c in range(n_cols):
        w, b = divmod(c, 64)
        bit = np.uint64(1) << np.uint64(b)
        col = (W[r:, w] & bit) != 0
        hits = np.nonzero(col)[0]
        if hits.size == 0:
            continue
        p = r + hits[0]
        if p != r:
            W[[r, p]] = W[[p, r]]
        mask = (W[:, w] & bit) != 0
        mask[r] = False
        W[mask] ^= W[r]
        r += 1
        if r == n_rows:
            break
    return r
