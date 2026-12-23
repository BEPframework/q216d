"""Test 4: The repaired Q216D trajectory hash + per-user keys, re-attacked.

Fix 1 (Definition 7.1 v2): chained SHA3-256 over a canonical binary encoding.
    H_0 = SHA3-256("Q216D-traj-v2" || user_id)
    H_i = SHA3-256(H_{i-1} || i (8 bytes) || |Psi(t_i)| as full float64 || state bits)
  - full float64, no rounding to 1/1000, so tiny differences still count
  - the index is hashed in, so reordering changes everything
  - chaining = streaming: update every frame, no need to store the history

Fix 2 (per-user isolation): keyed version with HMAC-SHA3-256 using a per-user secret.
  Without the user's key, nobody can compute or verify that user's fingerprint.

Fix 3 (per-dimension key signatures, for encryption): HKDF derives a separate
  256-bit key for each (density k, dimension d) from the user's master secret,
  and data is encrypted with AES-256-GCM (authenticated encryption).
"""
import hashlib, hmac, os, struct, random, time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidTag

def traj_hash_v2(mags, states=None, user_id=b"", key=None):
    def H(data):
        if key is None:
            return hashlib.sha3_256(data).digest()
        return hmac.new(key, data, hashlib.sha3_256).digest()
    h = H(b"Q216D-traj-v2" + user_id)
    for i, m in enumerate(mags):
        s = states[i] if states else 0
        h = H(h + struct.pack(">Qd", i, m) + s.to_bytes(28, "big"))  # 216 state bits fit in 27 bytes
    return h

random.seed(1)
def random_history(n): return [random.uniform(0, 50.0) for _ in range(n)]
hx = lambda b: b.hex()[:16] + "…"

print("=== TEST 4: Repaired Q216D (SHA3 chain + per-user keys) ===\n")

# A) output size
outs = {traj_hash_v2(random_history(50)) for _ in range(2000)}
print(f"A) Output: 256 bits. 2,000 random histories -> {len(outs)} distinct hashes")

# B) brute-force collision attempt (old hash broke in 196 tries)
t0 = time.time(); seen = set(); tries = 0; found = False
while time.time() - t0 < 20:
    h = traj_hash_v2(random_history(5)); tries += 1
    if h in seen: found = True; break
    seen.add(h)
print(f"B) Collision search: {tries:,} tries in 20s -> {'FOUND' if found else 'none found'}"
      f"  (expected work for a collision: ~2^128 = 3.4e38 tries)")

# C) the swap attack
hist = random_history(100); forged = hist[:]; forged[3], forged[31] = forged[31], forged[3]
print(f"C) Swap entries 3 and 31: {hx(traj_hash_v2(hist))} vs {hx(traj_hash_v2(forged))} "
      f"-> same = {traj_hash_v2(hist)==traj_hash_v2(forged)}")

# D) forgery: try to hit a target by appending one value. Measure cost of matching
#    just the first n bits, to show how cost doubles per bit.
target = traj_hash_v2(random_history(30)); base = random_history(29)
def first_bits(b, n): return int.from_bytes(b, "big") >> (256 - n)
print("D) Forgery by appending one value (old hash: done in 1 step):")
for nbits in (8, 12, 16):
    t0 = time.time(); attempts = 0
    while True:
        attempts += 1
        cand = traj_hash_v2(base + [random.uniform(0, 50)])
        if first_bits(cand, nbits) == first_bits(target, nbits): break
    print(f"   matching first {nbits:>2} bits took {attempts:>7,} tries ({time.time()-t0:.2f}s)")
rate = attempts / max(time.time()-t0, 1e-9)
print(f"   full 256 bits at this rate: ~2^256 tries -> about 10^{(256*0.30103 - __import__('math').log10(rate) - 7.5):.0f} years")

# E) avalanche
hist = random_history(200); base_h = int.from_bytes(traj_hash_v2(hist), "big"); flips = []
for _ in range(1000):
    h2 = hist[:]; j = random.randrange(200); h2[j] += 1e-9
    flips.append(bin(base_h ^ int.from_bytes(traj_hash_v2(h2), "big")).count("1"))
print(f"E) Avalanche: a 0.000000001 change flips {sum(flips)/len(flips):.1f} of 256 bits (ideal ~128; old hash: 1.8 of 32)")

# F) per-user isolation
same = random_history(100)
ka, kb = os.urandom(32), os.urandom(32)
ha = traj_hash_v2(same, user_id=b"user-A", key=ka)
hb = traj_hash_v2(same, user_id=b"user-B", key=kb)
guess = traj_hash_v2(same, user_id=b"user-A", key=os.urandom(32))
print(f"F) Same trajectory, two users: {hx(ha)} vs {hx(hb)} | attacker without A's key: {hx(guess)} -> match A = {guess==ha}")

# G) per-dimension keys + AES-256-GCM, re-run the known-plaintext attack from Test 2
master = os.urandom(32)
def dim_key(master, k, d, user=b"user-A"):
    return HKDF(algorithm=hashes.SHA3_256(), length=32, salt=user,
                info=f"Q216D/density{k}/dim{d}".encode()).derive(master)
key_5_3 = dim_key(master, 5, 3)
msg = b"Wire $50,000 to account 1234 by Friday."
nonce = os.urandom(12)
ct = AESGCM(key_5_3).encrypt(nonce, msg, b"Q216D")
ks_known = bytes(c ^ p for c, p in zip(ct[:8], b"Wire $50"))
print("\nG) Per-dimension keys (HKDF) + AES-256-GCM:")
print(f"   key for density 5/dim 3: {hx(key_5_3)}   density 5/dim 4: {hx(dim_key(master,5,4))}  (unrelated)")
print(f"   attacker recovers 8 keystream bytes from known plaintext: {ks_known.hex()}")
print(f"   ...but the key is 256 bits: brute force = 2^256 tries; no 'nearby key' shortcut exists")
tampered = bytearray(ct); tampered[10] ^= 1
try:
    AESGCM(key_5_3).decrypt(nonce, bytes(tampered), b"Q216D"); print("   tamper: NOT detected")
except InvalidTag:
    print("   tamper test: flipping one ciphertext bit -> decryption REFUSED (tampering detected)")
print(f"   correct key decrypts: {AESGCM(key_5_3).decrypt(nonce, ct, b'Q216D').decode()!r}")
try:
    AESGCM(dim_key(master,5,4)).decrypt(nonce, ct, b"Q216D"); print("   wrong dim key: decrypted?!")
except InvalidTag:
    print("   wrong dimension's key (density 5/dim 4): REFUSED")
