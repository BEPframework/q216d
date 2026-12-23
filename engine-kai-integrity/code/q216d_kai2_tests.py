#!/usr/bin/env python3
"""
q216d_kai2_tests.py — attacks on Q216D-KAI v2 (December 6, 2026)

Every number is a count of attempts that SUCCEEDED for the attacker unless the row says otherwise.
Fresh random keys each run, so counts that are not 0 % or 100 % vary slightly between runs;
the record-slot choices use seed 20261206.
Usage: python q216d_kai2_tests.py [output_dir]
"""
import copy, csv, hashlib, json, os, random, sys, time

from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV

import q216d_kai2 as K
from q216d_kai2 import KAI2, Verifier, Signature, Cert, KAIError, SLOTS

N = 500
rng = random.Random(20261206)


def steal(a: KAI2) -> KAI2:
    """Full device compromise: a byte-for-byte copy of everything the device holds at this instant."""
    t = copy.copy(a)
    t.void, t.vector = copy.copy(a.void), copy.copy(a.vector)
    t.void.slot, t.vector.slot = dict(a.void.slot), dict(a.vector.slot)
    t.gen, t.events, t.leaves, t.certs = dict(a.gen), list(a.events), list(a.leaves), list(a.certs)
    t.th = copy.deepcopy(a.th); t._prev = list(a._prev); t._epoch_hash = a._epoch_hash.copy()
    return t


def run(a, steps):
    for _ in range(steps): a.step()


def follow(v, a):
    for c in a.certs[v.latest:]: v.accept_cert(c)


def copy_verifier(v):
    w = copy.copy(v); w.certs = dict(v.certs); w.equivocations = []
    return w


def opens(key, identity, blob, slot):
    try:
        K.open_with(key, identity, blob, slot); return True
    except KAIError:
        return False


def main(outdir):
    t0 = time.time(); R = {"config": {"trials": N, "epoch_len": 32}}; rows = []

    def row(group, name, hits, total, want):
        rows.append((group, name, hits, total, want)); print(f"[{group}] {name}: {hits}/{total}  (secure value: {want})")

    # ================= signatures and certificates
    a = KAI2("alice"); run(a, 32 * 12)
    v = Verifier("alice", a.identity_pub); follow(v, a)
    g = "signatures, third-party verifier holding only the identity key"
    msgs = [os.urandom(24) for _ in range(N)]
    sigs = [a.sign(m) for m in msgs]
    row(g, "genuine signatures accepted", sum(v.verify(m, s) for m, s in zip(msgs, sigs)), N, "all")
    row(g, "random signature bytes", sum(v.verify(m, Signature(a.epoch, a.root(), len(a.leaves), (os.urandom(64), os.urandom(3309)))) for m in msgs), N, 0)
    row(g, "valid signature, different message", sum(v.verify(os.urandom(24), s) for s in sigs), N, 0)
    row(g, "valid signature relabelled to another epoch", sum(v.verify(m, Signature(s.epoch - 1, s.root, s.n_events, s.sigs)) for m, s in zip(msgs, sigs)), N, 0)
    row(g, "only the Ed25519 half valid", sum(v.verify(m, Signature(s.epoch, s.root, s.n_events, (s.sigs[0], os.urandom(3309)))) for m, s in zip(msgs, sigs)), N, 0)
    row(g, "only the ML-DSA half valid", sum(v.verify(m, Signature(s.epoch, s.root, s.n_events, (os.urandom(64), s.sigs[1]))) for m, s in zip(msgs, sigs)), N, 0)
    eve = KAI2("alice"); run(eve, 32 * 12)                       # impostor: same name, own secret, own chain
    ve = Verifier("alice", a.identity_pub)
    row(g, "impostor's certificates accepted", sum(ve.accept_cert(c) for c in eve.certs), len(eve.certs), 0)
    follow(ve, a)
    row(g, "impostor's signatures accepted", sum(ve.verify(m, eve.sign(m)) for m in msgs[:100]), 100, 0)
    c = a.certs[-1]; vt = Verifier("alice", a.identity_pub)
    for cc in a.certs[:-1]: vt.accept_cert(cc)
    bad = 0
    for _ in range(N):
        r = bytearray(c.root); r[rng.randrange(32)] ^= 1 << rng.randrange(8)
        bad += copy_verifier(vt).accept_cert(Cert(c.identity, c.epoch, c.pub, bytes(r), c.n_events, c.sigs))
    row(g, "certificate with altered history fingerprint", bad, N, 0)

    # ================= stolen device
    g = "stolen device (complete copy of all secrets)"
    thief = steal(a)
    row(g, "thief signs in the stolen epoch", sum(v.verify(m, thief.sign(m)) for m in msgs[:100]), 100, "all (expected: theft is theft until rotation)")
    back = 0
    for m in msgs:
        s = Signature(thief.epoch - 1, thief.root(), len(thief.leaves), ())
        back += v.verify(m, Signature(s.epoch, s.root, s.n_events, K._sign2(thief._keys, s.body("alice", m))))
    row(g, "thief backdates a signature to an earlier epoch", back, N, 0)
    FT = 60; fresh_ok = pinned_ok = caught = late_hist = late_fresh = 0
    for _ in range(FT):
        thief = steal(a); old = steal(a); vf = copy_verifier(v); vp = copy_verifier(v)
        vs = copy_verifier(v); vs.fresh_only = True
        run(a, 32); run(thief, 32)
        follow(vp, a); follow(vs, a); follow(v, a)
        m = os.urandom(24)
        fresh_ok += vf.accept_cert(thief.certs[-1]) and vf.verify(m, thief.sign(m))     # verifier never saw the real epoch
        pinned_ok += vp.accept_cert(thief.certs[-1]) or vp.verify(m, thief.sign(m))     # verifier already has the real epoch
        caught += len(vp.equivocations) > 0
        s_old = old.sign(m)                                                              # stolen key, used after rotation
        late_hist += vp.verify(m, s_old); late_fresh += vs.verify(m, s_old)
    row(g, "thief's next-epoch key accepted by a verifier that has NOT seen the real one", fresh_ok, FT, "all (limit: needs a pinned or public log)")
    row(g, "thief's next-epoch key accepted by a verifier that HAS the real one", pinned_ok, FT, 0)
    row(g, "clone proven by two conflicting certificates (detections)", caught, FT, "all")
    row(g, "stolen key used after rotation, verifier keeps history", late_hist, FT, "all (limit: indistinguishable from an old message)")
    row(g, "stolen key used after rotation, verifier accepts newest epoch only", late_fresh, FT, 0)

    # ================= history proofs
    g = "flip-history proofs"
    n = len(a.leaves); root = a.root(); ok = t1 = t2 = t3 = 0
    other = eve.root()
    for _ in range(N):
        i = rng.randrange(n); ev, salt, nn, proof = a.disclose(i)
        ok += K.verify_disclosure(root, nn, i, ev, salt, proof)
        e2 = bytearray(ev); e2[rng.randrange(len(e2))] ^= 1 << rng.randrange(8)
        t1 += K.verify_disclosure(root, nn, i, bytes(e2), salt, proof)
        t2 += K.verify_disclosure(root, nn, (i + 1) % nn, ev, salt, proof)
        t3 += K.verify_disclosure(other, nn, i, ev, salt, proof)
    row(g, "true event proved against the fingerprint", ok, N, "all")
    row(g, "altered event accepted", t1, N, 0)
    row(g, "event claimed at a different position accepted", t2, N, 0)
    row(g, "event accepted against another identity's fingerprint", t3, N, 0)
    cN = a.certs[-1]; i = rng.randrange(cN.n_events); ev, salt, _, _ = a.disclose(i)
    R["proof_against_signed_certificate_root"] = K.verify_disclosure(cN.root, cN.n_events, i, ev, salt, K.merkle_proof(a.leaves[:cN.n_events], i))
    R["history"] = {"events": n, "steps": a.step_n, "proof_hashes": len(a.disclose(0)[3])}

    # ================= slot encryption
    g = "slot encryption"
    recs = [(s, a.seal(s, b"memory")) for s in (rng.choice(SLOTS) for _ in range(N))]
    row(g, "owner opens own records", sum(opens(a.slot_key(s), "alice", b, s) for s, b in recs), N, "all")
    tam = mov = 0
    for s, b in recs:
        x = bytearray(b); p = rng.randrange(len(x) * 8); x[p // 8] ^= 1 << (p % 8); tam += opens(a.slot_key(s), "alice", bytes(x), s)
        s2 = rng.choice([q for q in SLOTS if q != s]); mov += opens(a.slot_key(s2), "alice", b, s2) or opens(a.slot_key(s2), "alice", bytes([s2[0], s2[1]]) + b[2:], s2)
    row(g, "one bit changed", tam, N, 0)
    row(g, "record moved or relabelled to another slot", mov, N, 0)
    one = 0
    for s, b in recs:                                    # attacker holds the whole VOID strand, nothing of VECTOR
        for guess in (bytes(32), a.void.slot[s], a.void.pool):
            one += opens(K.hkdf(a.void.slot[s] + guess, "seal", s[0], s[1], a.gen[s]), "alice", b, s)
    row(g, "one strand stolen (VOID only): records opened (3 guesses each)", one, 3 * N, 0)
    leak = rng.choice(SLOTS); lk = a.slot_key(leak)
    row(g, "one slot key leaked: share of all records opened", sum(s == leak and opens(lk, "alice", b, s) for s, b in recs), N, "about 1 in 108")
    old_recs = [(s, a.seal(s, b"old")) for s in SLOTS]
    run(a, 32 * 4); thief = steal(a)
    row(g, "device stolen 4 epochs later: older records opened (forward secrecy)",
        sum(opens(thief.slot_key(s, gen=K.HDR.unpack(b[:K.HDR.size])[2]), "alice", b, s) for s, b in old_recs), len(SLOTS), 0)

    # ================= healing after theft: share of NEW records the thief can still open
    buckets = ["same epoch", "1", "2", "3-4", "5-8", "9-16"]

    def bucket(d):
        return 0 if d == 0 else 1 if d == 1 else 2 if d == 2 else 3 if d <= 4 else 4 if d <= 8 else 5

    heal = {}
    for label, mode, ent in [("helix, fresh entropy every epoch + flip rotation", "epoch", os.urandom),
                             ("helix, fresh entropy only when a slot flips", "flip", os.urandom),
                             ("helix, no fresh input (deterministic)", "epoch", lambda k: bytes(k))]:
        b_ = KAI2("bob", heal=mode, entropy=ent); run(b_, 32 * 10 + 16)
        th = steal(b_); e0 = b_.epoch; snap = {s: (b_.gen[s], b_.slot_key(s)) for s in SLOTS}
        hit = [0] * 6; tot = [0] * 6
        for _ in range(32 * 16 + 16):
            b_.step(); th.step()
            s = rng.choice(SLOTS); blob = b_.seal(s, b"new memory"); gen = K.HDR.unpack(blob[:K.HDR.size])[2]
            got = opens(th.slot_key(s, gen=gen), "bob", blob, s) or (snap[s][0] == gen and opens(snap[s][1], "bob", blob, s))
            i = bucket(b_.epoch - e0); hit[i] += got; tot[i] += 1
        heal[label] = {buckets[i]: [hit[i], tot[i]] for i in range(6)}
    key = os.urandom(32); tk = key; hit = [0] * 6; tot = [0] * 6        # conventional single-key ratchet
    for st in range(17, 32 * 16 + 16 + 17):
        if st % 32 == 0: key = K.hkdf(key, "plain", os.urandom(32)); tk = K.hkdf(tk, "plain", os.urandom(32))
        nonce = os.urandom(12); ct = AESGCMSIV(key).encrypt(nonce, b"new memory", b"")
        try: AESGCMSIV(tk).decrypt(nonce, ct, b""); got = 1
        except Exception: got = 0
        i = bucket(st // 32); hit[i] += got; tot[i] += 1
    heal["conventional single-key ratchet, fresh entropy every epoch"] = {buckets[i]: [hit[i], tot[i]] for i in range(6)}
    R["healing_after_theft_readable_new_records_by_epochs_since_theft"] = heal
    for k_, v_ in heal.items(): print("[healing]", k_, {b: f"{h}/{t}" for b, (h, t) in v_.items()})

    # ================= cost
    m = os.urandom(24); t = time.perf_counter(); [a.sign(m) for _ in range(50)]; ts = (time.perf_counter() - t) / 50
    s = a.sign(m); follow(v, a); t = time.perf_counter(); [v.verify(m, s) for _ in range(200)]; tv = (time.perf_counter() - t) / 200
    t = time.perf_counter(); run(a, 64); tstep = (time.perf_counter() - t) / 64
    R["cost"] = {"sign_ms": round(ts * 1000, 3), "verify_ms": round(tv * 1000, 3), "engine_step_with_key_updates_ms": round(tstep * 1000, 3),
                 "signature_bytes": 64 + len(s.sigs[1]) + 32 + 16, "public_key_bytes": 32 + len(a.identity_pub[1]),
                 "sealed_record_overhead_bytes": K.HDR.size + 12 + 16}
    R["rows"] = [{"group": g_, "test": n_, "attacker_successes": h, "attempts": t_, "secure_value": str(w)} for g_, n_, h, t_, w in rows]
    R["runtime_s"] = round(time.time() - t0, 1)
    os.makedirs(outdir, exist_ok=True)
    json.dump(R, open(os.path.join(outdir, "kai2_results.json"), "w"), indent=1)
    with open(os.path.join(outdir, "kai2_table.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["group", "test", "count", "attempts", "secure_value"])
        for r_ in rows: w.writerow(r_)
        for k_, v_ in heal.items():
            for b, (h, t_) in v_.items(): w.writerow(["healing: new records thief can open", f"{k_} | epochs since theft: {b}", h, t_, "0 after the theft epoch"])
    print(json.dumps({k_: R[k_] for k_ in ("history", "cost", "proof_against_signed_certificate_root", "runtime_s")}, indent=1))
    return R


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
