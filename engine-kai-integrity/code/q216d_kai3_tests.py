#!/usr/bin/env python3
"""
q216d_kai3_tests.py — attacks on Q216D-KAI v3 (December 6, 2026)
Counts are attacker successes unless the row says otherwise. Fresh random keys each run.
Usage: python q216d_kai3_tests.py [output_dir] [dir_with_100.atr_and_101.atr]
"""
import copy, csv, hashlib, json, math, os, pickle, random, struct, sys, time
from collections import Counter

import q216d_kai2 as K2
import q216d_kai3 as K
from q216d_kai3 import (CertLog, Cert3, Device, KAIError, LocalLink, MixedEntropy, Pair, ProcessLink, Sig3, Verifier3,
                        make_revocation, recovery_pub, sha3)
from q216d_kai2 import SLOTS, HDR

rng = random.Random(20261206)
ZERO = lambda n: bytes(n)


class DetEntropy:                      # deterministic stand-in, ONLY for the cross-machine test vector
    def __init__(self, tag): self.tag, self.i = tag, 0
    def __call__(self, n): self.i += 1; return sha3(self.tag + struct.pack(">Q", self.i))[:n]


def setup(process=False, entA=os.urandom, entB=os.urandom, seedA=None, seedB=None, pair_key=None, epoch_len=32):
    pk = pair_key or os.urandom(32)
    A = Device("void", "alice", seedA, entropy=entA, debug=True)
    link = ProcessLink("alice", pk, seedB, debug=True) if process else LocalLink(Device("vector", "alice", seedB, entropy=entB, debug=True), pk)
    rec = os.urandom(32); log = CertLog()
    p = Pair("alice", A, link, epoch_len, log)
    log.register("alice", p.identity_pub, recovery_pub(rec))
    return p, log, rec


def verifier(p, log, rec, fresh_only=False):
    v = Verifier3("alice", p.identity_pub, recovery_pub(rec), fresh_only, log.pub); v.sync(log); return v


def run(p, n):
    for _ in range(n): p.step()


def image(dev):                        # a memory image of one device, as bytes
    return pickle.dumps(dev.export())


def fork_pair(p, imgA, imgB, entA=os.urandom, entB=os.urandom):
    """Thief holding images of BOTH devices builds a working copy of the pair."""
    A2, B2 = Device.restore(pickle.loads(imgA), entA), Device.restore(pickle.loads(imgB), entB)
    q = Pair.__new__(Pair)
    q.identity, q.A, q.epoch_len, q.log = p.identity, A2, p.epoch_len, p.log
    q.link = LocalLink(B2, B2.pair_key, ctr=B2.ctr)
    q.pubB, q.identity_pub = p.pubB, p.identity_pub
    q.events, q.certs, q.alarms, q.step_n = list(p.events), list(p.certs), [], p.step_n
    q.th, q._prev = copy.deepcopy(p.th), list(p._prev)
    return q


def steal_both(p, **kw):
    imgB = pickle.dumps(p.link.call("dump")); return fork_pair(p, image(p.A), imgB, **kw)


def opens(key, blob, slot):
    try: K2.open_with(key, "alice", blob, slot); return True
    except KAIError: return False


def read_atr(path):
    beats = set(range(1, 14)) | {34, 35, 38}
    b = open(path, "rb").read(); t = 0; out = []; i = 0
    while i + 1 < len(b):
        w = b[i] | (b[i + 1] << 8); i += 2; code, d = w >> 10, w & 1023
        if code == 0 and d == 0: break
        if code == 59: t += struct.unpack("<i", bytes([b[i + 2], b[i + 3], b[i], b[i + 1]]))[0]; i += 4
        elif code in (60, 61, 62): pass
        elif code == 63: i += d + (d & 1)
        else:
            t += d
            if code in beats: out.append(t)
    rr = [y - x for x, y in zip(out, out[1:]) if 108 <= y - x <= 720]
    return [(y // 3) - (x // 3) for x, y in zip(rr, rr[1:])]          # interval differences in 8.3 ms steps


def main(outdir, atr_dir=None):
    t0 = time.time(); R = {}; rows = []

    def row(group, name, hits, total, want):
        rows.append((group, name, hits, total, want)); print(f"[{group}] {name}: {hits}/{total}  (secure value: {want})")

    # ================= two real processes
    p, log, rec = setup(process=True); run(p, 32 * 6)
    v = verifier(p, log, rec)
    R["processes"] = {"void_device_pid": os.getpid(), "vector_device_pid": p.link.pid, "separate": os.getpid() != p.link.pid}
    N = 200; msgs = [os.urandom(24) for _ in range(N)]; sigs = [p.sign(m) for m in msgs]
    g = "signatures (two devices in two processes, third-party verifier, logged certificates)"
    row(g, "genuine co-signed signatures accepted", sum(v.verify(m, s) for m, s in zip(msgs, sigs)), N, "all")
    junk = lambda: (os.urandom(64), os.urandom(3309))
    row(g, "random bytes", sum(v.verify(m, Sig3(s.epoch, s.root, s.n_events, junk(), junk())) for m, s in zip(msgs, sigs)), N, 0)
    row(g, "valid signature, different message", sum(v.verify(os.urandom(24), s) for s in sigs), N, 0)
    row(g, "only device A's half valid", sum(v.verify(m, Sig3(s.epoch, s.root, s.n_events, s.sigsA, junk())) for m, s in zip(msgs, sigs)), N, 0)
    row(g, "only device B's half valid", sum(v.verify(m, Sig3(s.epoch, s.root, s.n_events, junk(), s.sigsB)) for m, s in zip(msgs, sigs)), N, 0)
    row(g, "device A's signature placed in both halves", sum(v.verify(m, Sig3(s.epoch, s.root, s.n_events, s.sigsA, s.sigsA)) for m, s in zip(msgs, sigs)), N, 0)

    # ================= ONE device stolen (memory image of the VOID device), no access to the other
    g = "one device stolen (full memory image), thief cannot reach the other device"
    thiefA = Device.restore(pickle.loads(image(p.A)))
    a1 = 0
    for m in msgs:
        sa = thiefA.sign_msg(sha3(m))
        a1 += v.verify(m, Sig3(thiefA.epoch, thiefA.root(), len(thiefA.leaves), sa, sa)) or v.verify(m, Sig3(thiefA.epoch, thiefA.root(), len(thiefA.leaves), sa, junk()))
    row(g, "thief signs alone", a1, N, 0)
    a2 = 0
    for _ in range(40):
        t = Device.restore(pickle.loads(image(p.A))); fake = Device("vector", "alice")           # thief invents the missing device
        pubA, pubF = t.prepare(), fake.prepare()
        c = Cert3("alice", t.epoch + 1, pubA, pubF, t.root(), len(t.leaves)); sa = K2._sign2(t.keys, c.body())
        c = Cert3(c.identity, c.epoch, c.pubA, c.pubB, c.root, c.n_events, sa, K2._sign2(fake.keys, c.body()))
        try: log.append_cert(c); a2 += 1
        except KAIError: pass
        a2 += copy.deepcopy(v).accept_cert(c)
    row(g, "thief rotates to a key pair of his own (log or verifier accepts)", a2, 80, 0)
    recs = [(s, p.seal(s, b"memory")) for s in (rng.choice(SLOTS) for _ in range(N))]
    row(g, "owner opens own records (both devices cooperating)", sum(p.open(b, s) == b"memory" for s, b in recs), N, "all")
    a3 = 0
    for s, b in recs:
        cA = thiefA.contribution(s, thiefA.gen[s])
        for guess in (bytes(32), cA, thiefA.strand.pool, thiefA.strand.slot[s]):
            a3 += opens(K2.hkdf(cA + guess, "seal", s[0], s[1], thiefA.gen[s]), b, s)
    row(g, "thief opens sealed records (4 guesses each)", a3, 4 * N, 0)
    p.link.close()

    # ================= one device stolen AND the thief can talk to the other device
    g = "one device stolen, thief CAN reach the other device"
    T = 15; first = detected = after = 0
    for _ in range(T):
        q, _, _ = setup(process=True); run(q, 40)
        st = pickle.loads(image(q.A)); ctr = q.link.ctr; slot = rng.choice(SLOTS); args = (slot, q.A.gen[slot])
        def req(c):
            mac = K.hmac.new(q.link.pair_key,   # the pairing key sits in the stolen device's memory
                              struct.pack(">Q", c) + b"contrib" + sha3(pickle.dumps(args)), hashlib.sha3_256).digest()
            return q.link.raw(c, mac, "contrib", args)
        try: req(ctr + 1); first += 1
        except KAIError: pass
        try: q.sign(b"owner's next request")
        except KAIError: detected += 1
        try: req(ctr + 2); after += 1
        except KAIError: pass
        q.link.close()
    row(g, "thief's first request answered (window before the owner's next action)", first, T, "all (limit)")
    row(g, "fork detected and device locked at the owner's next request (detections)", detected, T, "all")
    row(g, "thief's requests answered after the lock", after, T, 0)

    # ================= BOTH devices stolen
    g = "both devices stolen (complete copies)"
    p, log, rec = setup(); run(p, 32 * 6); v = verifier(p, log, rec); vf = verifier(p, log, rec, fresh_only=True)
    T = 20; cur = late = late_fresh = lost_race = 0
    for _ in range(T):
        th = steal_both(p); m = os.urandom(24)
        cur += v.verify(m, th.sign(m))
        run(p, 32); v.sync(log); vf.sync(log)                    # owner rotates and logs first
        s_old = th.sign(m); late += v.verify(m, s_old); late_fresh += vf.verify(m, s_old)
        run(th, 32)                                              # thief tries to rotate: the log refuses
        nv = verifier(p, log, rec)                               # a verifier who has never met alice before
        lost_race += nv.verify(m, th.sign(m)) or (len(th.alarms) == 0)
    row(g, "thief signs during the stolen epoch", cur, T, "all (limit: until the next rotation)")
    row(g, "after the owner rotates: thief's new-epoch key accepted by a brand-new verifier", lost_race, T, 0)
    row(g, "after the owner rotates: stolen old key, verifier accepts newest epoch only", late_fresh, T, 0)
    row(g, "after the owner rotates: stolen old key, verifier keeps history", late, T, "all (limit: looks like an old message)")
    T = 10; won = alarm = revoked_ok = 0
    for _ in range(T):
        q, lg, rc = setup(); run(q, 32 * 2); th = steal_both(q)
        run(th, 32)                                              # thief rotates FIRST and gets into the log
        w = verifier(q, lg, rc); m = os.urandom(24); s = th.sign(m); won += w.verify(m, s)
        run(q, 32); alarm += len(q.alarms) > 0                   # owner's rotation is refused: alarm
        lg.append_revoke(make_revocation(rc, "alice", th.A.epoch)); w.sync(lg)
        revoked_ok += w.verify(m, s) or w.verify(m, th.sign(m))
    row(g, "thief rotates first: his key accepted until the owner notices", won, T, "all (limit)")
    row(g, "thief rotates first: owner alarmed at own next rotation (detections)", alarm, T, "all")
    row(g, "thief rotates first: thief's signatures accepted after recovery-key revocation", revoked_ok, T, 0)
    heal = {"same epoch": [0, 0], "later epochs": [0, 0]}
    th = steal_both(p); e0 = p.A.epoch
    for _ in range(32 * 6):
        p.step(); th.step(); s = rng.choice(SLOTS); blob = p.seal(s, b"new"); gen = HDR.unpack(blob[:HDR.size])[2]
        try: got = opens(th._key(s, gen), blob, s)
        except KAIError: got = False
        b = "same epoch" if p.A.epoch == e0 else "later epochs"; heal[b][0] += got; heal[b][1] += 1
    row(g, "new records the thief opens in the theft epoch", *heal["same epoch"], "all (limit)")
    row(g, "new records the thief opens after the next rotation", *heal["later epochs"], 0)

    # ================= certificate log
    g = "certificate log"
    v = verifier(p, log, rec); T = 50; tam = split = 0
    for _ in range(T):
        k = rng.randrange(1, len(log.entries)); keep = log.entries[k]
        c = keep[1]; log.entries[k] = ("cert", Cert3(c.identity, c.epoch, c.pubA, c.pubB, os.urandom(32), c.n_events, c.sigsA, c.sigsB))
        try: verifier(p, log, rec); tam += 1
        except KAIError: pass
        evil = copy.copy(log); evil.entries = list(log.entries); evil.heads = log.heads[:k + 1]      # operator rewrites history, re-signs
        for e in evil.entries[k:]: evil.heads.append(sha3(evil.heads[-1] + sha3(pickle.dumps(e))))
        try: copy.deepcopy(v).sync(evil); split += 1
        except KAIError: pass
        log.entries[k] = keep
    row(g, "entry altered without re-chaining: new verifier accepts", tam, T, 0)
    row(g, "operator rewrites and re-signs history: existing verifier accepts", split, T, 0)
    sq = 0
    for _ in range(100):
        try: log.append_cert(Cert3("alice", p.A.epoch + 1, (os.urandom(32), os.urandom(1952)), (os.urandom(32), os.urandom(1952)), os.urandom(32), 1, junk(), junk())); sq += 1
        except KAIError: pass
    row(g, "keyless attacker squats the next epoch", sq, 100, 0)

    # ================= heartbeat entropy
    if atr_dir and os.path.exists(os.path.join(atr_dir, "100.atr")):
        d100, d101 = read_atr(os.path.join(atr_dir, "100.atr")), read_atr(os.path.join(atr_dir, "101.atr"))
        g = "heartbeat entropy (MIT-BIH records 100 and 101, 8.3 ms resolution)"
        guess = {}
        for k in (1, 2, 3, 4, 6, 8, 12, 16):
            m = max(1, int(65536 ** (1 / k))); hit = tot = 0
            for train, test in ((d101, d100), (d100, d101)):
                top = {x for x, _ in Counter(train).most_common(m)}
                for i in range(0, len(test) - k, k):
                    hit += all(x in top for x in test[i:i + k]); tot += 1
            guess[k] = [hit, tot]
            row(g, f"attacker with 65,536 guesses recovers an epoch's heartbeat input, {k} beat(s) per epoch", hit, tot, "falls toward 0 as beats increase")
        R["heartbeat_guessing"] = guess
        def hrv_heal(use_hrv):
            beats = iter(d100 + d101)
            entA = MixedEntropy(beats, os_source=ZERO) if use_hrv else ZERO
            q, _, _ = setup(entA=entA, entB=ZERO); run(q, 32 * 3)
            th = steal_both(q, entA=ZERO, entB=ZERO); e0 = q.A.epoch; hit = tot = 0
            for _ in range(32 * 5):
                q.step(); th.step()
                if q.A.epoch == e0: continue
                s = rng.choice(SLOTS); blob = q.seal(s, b"new"); gen = HDR.unpack(blob[:HDR.size])[2]
                try: hit += opens(th._key(s, gen), blob, s)
                except KAIError: pass
                tot += 1
            return hit, tot
        row(g, "OS randomness failed on both devices, NO heartbeat: thief opens new records after rotation", *hrv_heal(False), "all (this is the failure)")
        row(g, "OS randomness failed on both devices, 171 heartbeats per epoch on one device: thief opens new records", *hrv_heal(True), 0)
        R["heartbeat_credit"] = {"bits_per_beat_credit": MixedEntropy.CREDIT_BITS_PER_BEAT, "beats_for_256_bits": math.ceil(256 / MixedEntropy.CREDIT_BITS_PER_BEAT)}

    # ================= cross-machine test vector (deterministic stand-in entropy; never use in production)
    q, _, _ = setup(entA=DetEntropy(b"A"), entB=DetEntropy(b"B"), seedA=b"\x11" * 32, seedB=b"\x22" * 32, pair_key=b"\x33" * 32); run(q, 32 * 4)
    R["test_vector"] = hashlib.sha3_256(q.A.root() + b"".join(c.body() for c in q.certs) + b"".join(q._key(s, q.A.gen[s]) for s in SLOTS)).hexdigest()
    print("TEST VECTOR (must be identical on every machine):", R["test_vector"])

    # ================= cost
    m = os.urandom(24); t = time.perf_counter(); ss = [p.sign(m) for _ in range(30)]; ts = (time.perf_counter() - t) / 30
    v = verifier(p, log, rec); t = time.perf_counter(); [v.verify(m, ss[0]) for _ in range(100)]; tv = (time.perf_counter() - t) / 100
    R["cost"] = {"sign_ms_in_process": round(ts * 1000, 2), "verify_ms": round(tv * 1000, 2),
                 "signature_bytes": 2 * (64 + len(ss[0].sigsA[1])) + 48, "identity_public_key_bytes": 2 * (32 + len(p.identity_pub[0][1]))}
    R["rows"] = [{"group": a, "test": b, "count": c, "attempts": d, "secure_value": str(e)} for a, b, c, d, e in rows]
    R["runtime_s"] = round(time.time() - t0, 1)
    os.makedirs(outdir, exist_ok=True)
    json.dump(R, open(os.path.join(outdir, "kai3_results.json"), "w"), indent=1)
    with open(os.path.join(outdir, "kai3_table.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["group", "test", "count", "attempts", "secure_value"]); w.writerows(rows)
    print(json.dumps({k: R[k] for k in R if k not in ("rows", "heartbeat_guessing")}, indent=1))
    return R


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".", sys.argv[2] if len(sys.argv) > 2 else None)
