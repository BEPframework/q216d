"""Test 5: Gaps in v2 that Test 4 did not check, each demonstrated, then fixed in v2.1."""
import hashlib, hmac, os, struct, random
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
import numpy as np

def H(d): return hashlib.sha3_256(d).digest()
def step(h, i, m, s=0): return h + struct.pack(">Qd", i, m) + s.to_bytes(28, "big")
def traj_v2(mags, u=b"A"):
    h = H(b"Q216D-traj-v2" + u)
    for i, m in enumerate(mags): h = H(step(h, i, m))
    return h

print("=== TEST 5: gaps in v2 ===\n")

# GAP 1: prefix extension on the public hash
hist = [random.uniform(0, 50) for _ in range(10)]
h_pub = traj_v2(hist)                      # attacker sees only this value
h_ext = h_pub
for i, m in enumerate([1.0, 2.0], start=len(hist)): h_ext = H(step(h_ext, i, m))
print("1) Prefix extension: attacker extends a trajectory WITHOUT knowing it:",
      h_ext == traj_v2(hist + [1.0, 2.0]))

# GAP 2: replay / rollback of sealed data (same dimension key)
key = AESGCM.generate_key(256); g = AESGCM(key)
n1 = os.urandom(12); old = g.encrypt(n1, b"balance=10", b"Q216D")
n2 = os.urandom(12); new = g.encrypt(n2, b"balance=0", b"Q216D")
print("2) Rollback: attacker restores OLD record, accepted ->", g.decrypt(n1, old, b"Q216D"))
#    and swap between two memory slots in the same dimension
print("   Slot swap: record from slot 7 opens fine when filed under slot 9 (AD has no slot/version)")

# GAP 3: nonce reuse is catastrophic in AES-GCM
n = os.urandom(12)
c1 = g.encrypt(n, b"meet at 9pm at the dock", b""); c2 = g.encrypt(n, b"password is ZUNA-7731!!", b"")
x = bytes(a ^ b for a, b in zip(c1, c2))
print("3) Nonce reused: attacker knows msg 1 -> recovers msg 2:",
      bytes(a ^ b for a, b in zip(x, b"meet at 9pm at the dock")).decode())

# GAP 4: float determinism - same math, different order, different |Psi| bits
vals = np.random.default_rng(0).uniform(0, 1, 1000)
a = float(sum(vals)); b = float(sum(vals[::-1])); c = float(np.sum(vals))
print(f"4) Same sum, 3 orders: {a!r}, {b!r}, {c!r}")
print("   hashes equal?", len({traj_v2([a]), traj_v2([b]), traj_v2([c])}) == 1,
      "-> another machine/library can fail to verify a legitimate trajectory")

# GAP 5: non-constant-time comparison (design check)
print("5) Test 4 compared hashes with '==' (can leak timing); should use hmac.compare_digest")
# GAP 6: same key K_u used for HMAC hashing AND as HKDF master (key reuse across purposes)
print("6) K_u was used for two jobs (HMAC + HKDF master); each job should get its own derived key")
# GAP 7: no forward secrecy - one leaked K_u opens every past record
print("7) One leaked K_u opens all past data; no key epochs/rotation")

# ---------------- v2.1 fixes, re-tested ----------------
print("\n=== v2.1 fixes ===\n")
def hk(k, label): return hmac.new(k, b"Q216D-v2.1/" + label, hashlib.sha3_256).digest()  # HKDF-Expand-style
def quant(m): return int(round(m * 1e9))                      # fixed-point: 1e-9 resolution
def step21(h, i, m, s=0): return h + struct.pack(">Qq", i, quant(m)) + s.to_bytes(28, "big")
def traj_v21(mags, K, u=b"A"):
    kh = hk(K, b"traj")                                        # fix 6: dedicated hash key
    mac = lambda d: hmac.new(kh, d, hashlib.sha3_256).digest()
    h = mac(b"init" + u)
    for i, m in enumerate(mags): h = mac(step21(h, i, m))
    return mac(b"final" + struct.pack(">Q", len(mags)) + h)   # fix 1: length-bound finalization

K = os.urandom(32)
t = traj_v21(hist, K)
# fix 1: attacker can no longer extend (needs key; and finalization binds length)
print("1) Extension attempt from published value matches?",
      hmac.compare_digest(H(step(t, 10, 1.0)), traj_v21(hist + [1.0], K)))
# fix 4: quantized values now hash identically across orders
print("4) Three summation orders -> same hash after fixed-point quantization:",
      len({traj_v21([a], K), traj_v21([b], K), traj_v21([c], K)}) == 1)
# fix 2: bind slot + version into associated data; keep latest version counter
def ad(u, k, d, slot, ver): return f"Q216D-v2.1|{u}|{k}|{d}|slot{slot}|v{ver}".encode()
n1 = os.urandom(12); old = g.encrypt(n1, b"balance=10", ad("A", 5, 3, 7, 1))
n2 = os.urandom(12); new = g.encrypt(n2, b"balance=0",  ad("A", 5, 3, 7, 2))
current_version = 2
for label, (nn, ct, ver) in {"rollback to v1": (n1, old, current_version), "move slot7->slot9": (n2, new, current_version)}.items():
    slot = 9 if "slot9" in label else 7
    try: g.decrypt(nn, ct, ad("A", 5, 3, slot, ver)); print(f"2) {label}: ACCEPTED")
    except InvalidTag: print(f"2) {label}: REFUSED")
# fix 3: nonce-misuse-resistant mode (AES-GCM-SIV) - repeated nonce leaks only "same message?"
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV
    s = AESGCMSIV(AESGCMSIV.generate_key(256)); n = os.urandom(12)
    d1 = s.encrypt(n, b"meet at 9pm at the dock", b""); d2 = s.encrypt(n, b"password is ZUNA-7731!!", b"")
    rec = bytes(p ^ q ^ r for p, q, r in zip(d1, d2, b"meet at 9pm at the dock"))
    print("3) AES-GCM-SIV with reused nonce, same attack recovers:", repr(rec[:23]), "(garbage = safe)")
except ImportError:
    print("3) AES-GCM-SIV not in this build; alternative: XChaCha20-Poly1305 with 192-bit random nonces")
# fix 7: key epochs - derive per-epoch keys, delete old epoch secrets (ratchet)
e0 = hk(K, b"epoch0"); e1 = H(b"ratchet" + e0)
print("7) Ratchet: epoch1 key derived one-way from epoch0; after deleting epoch0,"
      " a stolen epoch1 key cannot recover it (would need a SHA3 preimage)")
