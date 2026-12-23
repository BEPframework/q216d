"""Readouts, scores and the pre-set decision rules."""
from __future__ import annotations
import numpy as np

RIDGES = [1e-6, 1e-4, 1e-2, 1.0]


def fit_predict(Xtr, Ytr, Xte, lam):
    """Ridge with an unpenalized intercept; features standardized on training rows; zero-variance columns dropped."""
    mu, sd = Xtr.mean(0), Xtr.std(0)
    keep = sd > 1e-12
    A = (Xtr[:, keep] - mu[keep]) / sd[keep]
    B = (Xte[:, keep] - mu[keep]) / sd[keep]
    ym = Ytr.mean(0)
    G = A.T @ A + lam * len(A) * np.eye(A.shape[1])
    W = np.linalg.solve(G, A.T @ (Ytr - ym))
    return B @ W + ym, int(keep.sum())


def nrmse(pred, tgt):
    return float(np.sqrt(np.sum((pred - tgt) ** 2) / np.sum((tgt - tgt.mean()) ** 2)))


def capacity(pred, tgt):
    return max(0.0, 1.0 - float(np.mean((pred - tgt) ** 2) / np.var(tgt)))


def state_stats(X):
    Xc = X - X.mean(0)
    sv = np.linalg.svd(Xc.astype(np.float64), compute_uv=False)
    lam = sv ** 2
    return dict(rank=int(np.sum(sv > 1e-10 * sv[0])) if sv[0] > 0 else 0,
                participation_ratio=float(lam.sum() ** 2 / np.sum(lam ** 2)) if lam.sum() > 0 else 0.0,
                frac_constant=float(np.mean(X.std(0) <= 1e-12)),
                top_singular_values=[float(v) for v in sv[:20]])


def rel_gain(eq, ec):
    return 1.0 - np.mean(eq) / np.mean(ec)


def boot(eq, ec, B=10000, seed=241221, alpha=0.05):
    eq, ec = np.asarray(eq), np.asarray(ec)
    n = len(eq)
    idx = np.random.default_rng(seed).integers(0, n, (B, n))
    g = 1.0 - eq[idx].mean(1) / ec[idx].mean(1)
    lo, hi = np.quantile(g, [alpha / 2, 1 - alpha / 2])
    return dict(gain=float(rel_gain(eq, ec)), lo=float(lo), hi=float(hi), _dist=g)


def holm(pvals: dict, alpha=0.05):
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items); out = {}; stop = False
    for r, (k, p) in enumerate(items):
        ok = (not stop) and p <= alpha / (m - r)
        if not ok:
            stop = True
        out[k] = ok
    return out


def boot_p(dist):
    """Two-sided bootstrap p-value for gain = 0 (percentile method)."""
    d = np.asarray(dist)
    return float(min(1.0, 2 * min(np.mean(d <= 0), np.mean(d >= 0))))


def decide(S, comparator, conventional, structural):
    """S[arm] = list of per-seed NARMA-10 test NRMSE, same seed order for every arm.
    Arms used: full, fully_disconnected, direct_input, substitute, conventional arms, structural arms."""
    R = {}
    full = S["full"]

    def strong(c):        # observed gain >= 10% and two-sided 95% lower bound > 0
        return c["gain"] >= 0.10 and c["lo"] > 0

    # Finding 1: input dependence
    f1 = {a: boot(full, S[a]) for a in ("fully_disconnected", "direct_input", "substitute")}
    R["finding1_input_dependent"] = dict(pass_=all(strong(c) for c in f1.values()),
                                         contrasts={a: _clean(c) for a, c in f1.items()})
    # Finding 2: competitive (lower bound of gain above -10%) against the calibration-selected comparator
    c2 = boot(full, S[comparator])
    R["finding2_competitive"] = dict(comparator=comparator, pass_=c2["lo"] > -0.10, contrast=_clean(c2),
                                     all_conventional={a: _clean(boot(full, S[a])) for a in conventional})
    # Finding 3: architectural advantage
    conv = {a: boot(full, S[a]) for a in conventional}
    hp = holm({a: boot_p(c["_dist"]) for a, c in conv.items()})
    beat_all = all(conv[a]["gain"] >= 0.10 and hp[a] and conv[a]["gain"] > 0 for a in conventional)
    primary = strong(conv[comparator])
    R["finding3_primary_vs_comparator"] = dict(pass_=primary, claim_gain_over_10pct_with_confidence=conv[comparator]["lo"] > 0.10)
    R["finding3_beats_every_conventional_holm"] = dict(pass_=beat_all, holm=hp)
    if primary:
        m = len(structural); a2 = 0.05 / m
        sc = {a: boot(full, S[a], alpha=a2) for a in structural}
        R["finding3_structural"] = dict(tested=True, bonferroni_alpha=a2,
                                        pass_=all(strong(c) for c in sc.values()),
                                        contrasts={a: _clean(c) for a, c in sc.items()})
    else:
        R["finding3_structural"] = dict(tested=False, reason="primary contrast did not succeed; structural contrasts reported descriptively",
                                        contrasts={a: _clean(boot(full, S[a])) for a in structural})
    return R


def _clean(c):
    return {k: v for k, v in c.items() if not k.startswith("_")}
