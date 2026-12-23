"""KAI-01 generation 2: statistical quality tests (avalanche, strict avalanche, output balance),
full strength and reduced rounds, with SHA3-256 through the same avalanche test as a reference.
Single-block messages of 255 random bytes (domain byte and padding as in kai01_gen2.kai01)."""
import sys, json, hashlib, time
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__))
import numpy as np
import kai01 as H, kai01_gen2 as G

U = np.uint32; MASK = (1 << 18) - 1
rng = np.random.default_rng(20261214)

def blocks_to_words(msgs):
    """msgs: list of 255-byte messages -> (B,12,12) padded single-block states."""
    out = np.empty((len(msgs), 144), dtype=U)
    for i, m in enumerate(msgs):
        p = bytearray(m) + G.DOMAIN; p[-1] |= 0x80
        x = int.from_bytes(bytes(p), 'little')
        out[i] = [(x >> (18 * w)) & MASK for w in range(144)]
    return out.reshape(-1, 12, 12)

def out_bits(S):
    flat = S.reshape(len(S), -1)[:, :15].astype(np.uint64)
    bits = np.zeros((len(S), 270), dtype=np.uint8)
    for w in range(15):
        for b in range(18): bits[:, 18 * w + b] = (flat[:, w] >> np.uint64(b)) & np.uint64(1)
    return bits[:, :256]

def flip(S, pos):
    T = S.copy().reshape(len(S), -1); T[:, pos // 18] ^= U(1 << (pos % 18)); return T.reshape(S.shape)

B = 2000
msgs = [rng.bytes(255) for _ in range(B)]
S0 = blocks_to_words(msgs)
positions = sorted(set(int(x) for x in np.linspace(0, 255 * 8 - 1, 64)))
res = {'avalanche': {}, 'notes': 'B=2000 messages; 64 input bit positions spread over the 255-byte block; 256 output bits'}
for r in [1, 2, 3, 4, 5, 6, 8, 12, 24]:
    base = out_bits(G.permute(S0.copy(), r))
    means, sac = [], np.zeros((len(positions), 256))
    for i, pos in enumerate(positions):
        d = out_bits(G.permute(flip(S0, pos), r)) ^ base
        means.append(d.mean()); sac[i] = d.mean(axis=0)
    res['avalanche'][r] = dict(mean_flip_fraction=float(np.mean(means)), min_over_inputs=float(np.min(means)),
                              max_over_inputs=float(np.max(means)), sac_max_abs_dev=float(np.abs(sac - .5).max()),
                              sac_cells_never_flipped=int((sac == 0).sum()))
    print('rounds', r, res['avalanche'][r], flush=True)

# SHA3-256 reference, same messages and input positions (bits of the 255-byte message)
sac = np.zeros((len(positions), 256)); means = []
def sha_bits(m): return np.unpackbits(np.frombuffer(hashlib.sha3_256(m).digest(), dtype=np.uint8))
basebits = np.array([sha_bits(m) for m in msgs])
for i, pos in enumerate(positions):
    d = np.array([sha_bits(bytes(m[:pos // 8]) + bytes([m[pos // 8] ^ (1 << (pos % 8))]) + bytes(m[pos // 8 + 1:])) for m in msgs]) ^ basebits
    means.append(d.mean()); sac[i] = d.mean(axis=0)
res['sha3_256_reference'] = dict(mean_flip_fraction=float(np.mean(means)), min_over_inputs=float(np.min(means)),
                                  max_over_inputs=float(np.max(means)), sac_max_abs_dev=float(np.abs(sac - .5).max()))
print('SHA3-256', res['sha3_256_reference'], flush=True)

# Output balance at 24 rounds: random and low-entropy (counter) messages, through the real kai01()
for name, gen in [('random', lambda i: rng.bytes(32)), ('counter', lambda i: i.to_bytes(4, 'little'))]:
    N = 20000
    outs = np.frombuffer(b''.join(G.kai01(gen(i)) for i in range(N)), dtype=np.uint8).reshape(N, 32)
    bits = np.unpackbits(outs, axis=1)
    p = bits.mean(axis=0)
    counts = np.bincount(outs.reshape(-1), minlength=256); exp = outs.size / 256
    chi2 = float(((counts - exp) ** 2 / exp).sum())
    res[f'balance_{name}'] = dict(n=N, bit_freq_min=float(p.min()), bit_freq_max=float(p.max()),
                                  max_abs_z=float(np.abs((p - .5) / np.sqrt(.25 / N)).max()),
                                  byte_chi2_255df=chi2, distinct_outputs=len({o.tobytes() for o in outs}))
    print(name, res[f'balance_{name}'], flush=True)
json.dump(res, open(_os.path.join(_os.getcwd(), 'kai_stats.json'), 'w'), indent=1)
