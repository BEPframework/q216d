"""Gen 3 combinations, plus a test of the symmetry explanation (reversal followed by a rotation is still a reflection)."""
# NOTE: the input file gen3_bridge_control.json (the random permutation) was not archived, so this script is kept for
# the record and cannot be rerun as is. Its printed results are in notes/kai/.
import sys, json
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__))
from kai01_gen3_lib import *
P1 = json.load(open(_os.path.join(_HERE, 'gen3_bridge_control.json')))['random_bridge_1']['perm']
refl = lambda k: [(17 - b + k) % 18 for b in range(18)]
res = {}
for name, L in {
    'reflection_bridge_rot5': lambda S: pi_with(bitperm(refl(5)))(H.rho(dmix(1, 10)(H.theta(S)))),
    'reflection_bridge_rot4': lambda S: pi_with(bitperm(refl(4)))(H.rho(dmix(1, 10)(H.theta(S)))),
    'G3a: theta + mix(1,7) + random bridge': lambda S: pi_with(bitperm(P1))(H.rho(dmix(1, 7)(H.theta(S)))),
    'G3b: theta_alt + mix(1,7) + random bridge': lambda S: pi_with(bitperm(P1))(H.rho(dmix(1, 7)(theta_alt(S)))),
    'theta_alt + mix(1,7) + mirror bridge': lambda S: H.pi(H.rho(dmix(1, 7)(theta_alt(S)))),
}.items():
    M = matrix(L); r = dict(rank=rank_gf2(M)); r['fixed_dims_L^n'] = fixed_dims(M) if r['rank'] == N else None
    res[name] = r; print(name, r, flush=True)
res['random_bridge_perm_used'] = P1
# Avalanche of full rounds (linear layer + mirror-pair + iota) for gen 2 and G3b, 1-3 rounds
import kai01_gen2 as G
def rounds_with(L, r, S):
    for i in range(r):
        S = G.mirror_pair(L(S)); S[:, 0, 0] ^= U(H.RC[i])
    return S
L3 = lambda S: pi_with(bitperm(P1))(H.rho(dmix(1, 7)(theta_alt(S))))
rng = np.random.default_rng(7); B = 1000
S0 = rng.integers(0, 1 << 18, (B, 12, 12), dtype=U)
for name, L in [('gen2', G.linear), ('G3b', L3)]:
    for r in (1, 2, 3):
        base = to_bits(rounds_with(L, r, S0.copy()))
        fr = []
        for pos in range(0, N, 81):
            T = S0.copy().reshape(B, -1); T[:, pos // 18] ^= U(1 << (pos % 18))
            fr.append((to_bits(rounds_with(L, r, T.reshape(B, 12, 12))) ^ base).mean())
        res[f'avalanche_{name}_{r}r'] = dict(mean=float(np.mean(fr)), min=float(np.min(fr)))
        print(name, r, res[f'avalanche_{name}_{r}r'], flush=True)
json.dump(res, open(_os.path.join(_os.getcwd(), 'gen3_final.json'), 'w'), indent=1)
