#!/usr/bin/env python3
"""
q216d_guard_experiment.py — does a Q216D state-transition guard add security on top of a
complete authenticated-encryption baseline?   (December 6, 2026)

Follow-up to "Encryption opportunity audit" (Dec 6, 2026), section "Most useful next experiment".

Baseline B (every arm has all of this):
    AES-256-GCM-SIV, per-session / per-direction / per-epoch keys (HKDF-SHA3-256), header
    (version, session, direction, sender, epoch, sequence) bound as associated data,
    strict sequence counter held in rollback-resistant storage, one-way epoch ratchet.
Guards added on top (each can be switched on alone):
    P  pairing   state stored as VOID/VECTOR complement pairs (10 / 01; MIRROR = 11, dim 5 only);
                 any other code is refused                                  (Formalization Def. 1.1)
    D  dynamics  a pole may change only if pre-flip stability < theta, stability moves at most a
                 bounded step per frame, dim-5 observer state and stability must equal their
                 deterministic functions of the other eight dimensions      (Defs. 4.1-4.3, Thm 4.2)
    H  history   keyed HMAC-SHA3-256 chain over every accepted frame        (Section 7 v2.1)
Conventional comparator:
    C  CRC-32 over the stored frame (32 check bits, versus 96 extra bits for P)

Frames come from the real integer engine (q216d_fixed.py, engine v3). Nothing is tuned on the
attack data: every bound in D is derived from the engine constants before any attack is run.
Needs: q216d_fixed.py on the import path, cryptography >= 42.
Usage: python q216d_guard_experiment.py [output_dir]
"""
import copy, csv, hashlib, hmac, json, os, random, struct, sys, time, zlib

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import q216d_fixed as QF

MASTER_SEED = 20261206
N_TRACES, T, N = 8, 600, 2000
ONE, THETA, DELTA, STAB_MIN = QF.ONE, QF.THETA, QF.DELTA_RESTORE, QF.STAB_MIN
TH5, LOW = QF.THETA5_V3, QF.LOW_V3
EPS = 1 << 12                                                    # ~1e-6 rounding slack
NOISE_MAX = QF.mul(QF.mul(QF.HALF, QF.q("0.12")), QF.NOISE_K)    # |noise| <= 0.5 * sigma * 1.8
REC_MAX = QF.mul(QF.mul(QF.GAMMA, QF.q("0.25")), QF.REC_K)       # recovery <= gamma/4 * 0.04
B_DN = QF.DRAIN_CAP + NOISE_MAX + EPS                            # largest legal one-frame drop
B_UP = NOISE_MAX + REC_MAX + EPS                                 # largest legal one-frame rise
NON5 = [i for i in range(108) if i % 9 != 4]
ARMS = {"B": "", "B+CRC": "C", "B+P": "P", "B+D": "D", "B+H": "H", "B+P+D": "PD",
        "B+P+H": "PH", "B+D+H": "DH", "Full B+P+D+H": "PDH"}
NET_ARMS = ["B", "B+CRC", "B+P", "B+D", "B+H", "Full B+P+D+H"]


# ------------------------------------------------------------------ engine traces
def snapshot(th):
    dims = [d for D in th.densities for d in D.dims]
    return (tuple(d.trit() for d in dims), tuple(d.stab for d in dims), th.mag)


def seed_for(label):
    return int.from_bytes(hashlib.sha3_256(f"{MASTER_SEED}/{label}".encode()).digest()[:8], "big")


def make_trace(label, steps):
    th = QF.Thruster(seed_for(label), engine="v3")
    frames = [snapshot(th)]
    for _ in range(steps):
        th.update(); frames.append(snapshot(th))
    return frames


# ------------------------------------------------------------------ state encodings
def plain_bits(trits):          # 1 bit per dimension, 2 bits for each dim 5  -> 120 bits
    out = []
    for i, t in enumerate(trits):
        out += [t >> 1, t & 1] if i % 9 == 4 else [t]
    return out


def decode_plain(bits):         # lenient: the unused dim-5 code 11 reads as MIRROR
    out, p = [], 0
    for i in range(108):
        if i % 9 == 4:
            v = bits[p] * 2 + bits[p + 1]; p += 2; out.append(2 if v == 3 else v)
        else:
            out.append(bits[p]); p += 1
    return out


PAIR = {0: (1, 0), 1: (0, 1), 2: (1, 1)}


def paired_bits(trits):         # VOID = 10, VECTOR = 01, MIRROR = 11  -> 216 bits
    out = []
    for t in trits:
        out += PAIR[t]
    return out


def decode_paired(bits, strict=True):
    out = []
    for i in range(108):
        a, b = bits[2 * i], bits[2 * i + 1]
        if a and b:
            if i % 9 != 4 and strict: return None
            out.append(2 if i % 9 == 4 else 0)
        elif not a and not b:
            if strict: return None
            out.append(0)
        else:
            out.append(0 if a else 1)
    return out


def bits_to_bytes(bits):
    v = 0
    for b in bits: v = (v << 1) | b
    return v.to_bytes((len(bits) + 7) // 8, "big")


def bytes_to_bits(b, n):
    v = int.from_bytes(b, "big")
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]


def s_bytes(S, mag):
    return b"".join(min(max(s, 0), (1 << 40) - 1).to_bytes(5, "big") for s in S) + (mag & (2**64 - 1)).to_bytes(8, "big")


# ------------------------------------------------------------------ guard D
def expected_obs(prev, k):
    tp, Sp = prev[0], prev[1]
    base, app, vep = 9 * k, 0, 0
    for i in range(9):
        if i == 4: continue
        ex = (Sp[base + i] - THETA) >> 3
        if tp[base + i] == 0: app += ex
        else: vep += ex
    if app > TH5 and vep < TH5: return 0
    if vep > TH5 and app < TH5: return 1
    if app < LOW and vep < LOW: return 2
    return tp[base + 4]


def check_D(prev, new):
    """True if `new` is a legal successor of `prev` under Defs. 4.1-4.3 (engine v3 constants)."""
    tp, Sp = prev[0], prev[1]
    tn, Sn = new[0], new[1]
    for k in range(12):
        base, tot = 9 * k, 0
        if tn[base + 4] != expected_obs(prev, k): return False
        for i in range(9):
            if i == 4: continue
            j = base + i
            s = Sn[j]; tot += s
            if tn[j] not in (0, 1): return False
            if tn[j] != tp[j]:                       # a flip: must have been below theta, then +0.55
                s -= DELTA
                if s >= THETA: return False
            if not STAB_MIN <= s <= ONE: return False
            if s < Sp[j] - B_DN or s > Sp[j] + B_UP: return False
        if Sn[base + 4] != (tot + 4) // 8: return False
    return True


# ------------------------------------------------------------------ baseline channel
def hkdf(key, info):
    return HKDF(algorithm=hashes.SHA3_256(), length=32, salt=b"Q216D-guard-v1", info=info).derive(key)


class Keys:
    def __init__(self, master, session, direction):
        self.session, self.direction, self.epoch = session, direction, 0
        self.secret = hkdf(master, b"epoch0" + session)
        self._c = {}

    def ratchet(self):
        self.secret = hkdf(self.secret, b"ratchet" + struct.pack(">I", self.epoch + 1))
        self.epoch += 1; self._c = {}

    def _lab(self, what):
        return what + self.session + bytes([self.direction]) + struct.pack(">I", self.epoch)

    def aead(self):
        if "a" not in self._c: self._c["a"] = AESGCMSIV(hkdf(self.secret, self._lab(b"aead")))
        return self._c["a"]

    def kc(self):
        if "c" not in self._c: self._c["c"] = hkdf(self.secret, self._lab(b"traj"))
        return self._c["c"]


HDR = struct.Struct(">B16sB8sIQ")
VERSION, SENDER = 2, b"thrustA\x00"
BODY_LEN = 27 + 108 * 5 + 8 + 4
REC_LEN = HDR.size + BODY_LEN + 32 + 16


def body_of(frame):
    b = bits_to_bytes(paired_bits(frame[0])) + s_bytes(frame[1], frame[2])
    return b + struct.pack(">I", zlib.crc32(b))


def chain_init(keys):
    return hmac.new(keys.kc(), b"init", hashlib.sha3_256).digest()


def chain_next(keys, chain, seq, body):
    return hmac.new(keys.kc(), chain + struct.pack(">Q", seq) + body, hashlib.sha3_256).digest()


def seal(keys, seq, frame, chain_prev, aead=None, session=None, direction=None, epoch=None):
    body = body_of(frame)
    ch = chain_next(keys, chain_prev, seq, body)
    ep = keys.epoch if epoch is None else epoch
    hdr = HDR.pack(VERSION, session or keys.session, keys.direction if direction is None else direction, SENDER, ep, seq)
    ct = (aead or keys.aead()).encrypt(struct.pack(">IQ", ep, seq), body + ch, hdr)
    return hdr + ct, ch


class Verifier:
    def __init__(self, keys, arm, counter, prev, chain):
        self.keys, self.arm, self.counter, self.prev, self.chain = keys, ARMS[arm], counter, prev, chain

    def receive(self, rec):
        if len(rec) != REC_LEN: return False, "length"
        hdr = rec[:HDR.size]
        ver, sess, dr, snd, ep, seq = HDR.unpack(hdr)
        if ver != VERSION: return False, "version"
        if sess != self.keys.session: return False, "session"
        if dr != self.keys.direction: return False, "direction"
        if snd != SENDER: return False, "sender"
        if ep != self.keys.epoch: return False, "epoch"
        if seq != self.counter + 1: return False, "sequence"
        try:
            pt = self.keys.aead().decrypt(struct.pack(">IQ", ep, seq), rec[HDR.size:], hdr)
        except InvalidTag:
            return False, "tag"
        body, ch = pt[:BODY_LEN], pt[BODY_LEN:]
        if "C" in self.arm and struct.unpack(">I", body[-4:])[0] != zlib.crc32(body[:-4]): return False, "crc"
        trits = decode_paired(bytes_to_bits(body[:27], 216), strict="P" in self.arm)
        if trits is None: return False, "pair"
        S = tuple(int.from_bytes(body[27 + 5 * i:32 + 5 * i], "big") for i in range(108))
        frame = (tuple(trits), S, int.from_bytes(body[567:575], "big"))
        if "D" in self.arm and not check_D(self.prev, frame): return False, "dynamics"
        if "H" in self.arm and not hmac.compare_digest(ch, chain_next(self.keys, self.chain, seq, body)):
            return False, "chain"
        self.counter, self.prev, self.chain = seq, frame, ch
        return True, "ok"


# ------------------------------------------------------------------ main
def main(outdir):
    t_start = time.time()
    rng = random.Random(MASTER_SEED)
    res = {"config": {"master_seed": MASTER_SEED, "traces": N_TRACES, "steps_per_trace": T, "trials_per_scenario": N,
                      "engine": "q216d_fixed v3", "B_DN": B_DN / ONE, "B_UP": B_UP / ONE}}
    traces = [make_trace(f"trace{i}", T) for i in range(N_TRACES)]
    master = hashlib.sha3_256(f"{MASTER_SEED}/master".encode()).digest()
    SESSION = hashlib.sha3_256(b"session-1").digest()[:16]

    def keys(session=SESSION, direction=1, epoch=0):
        k = Keys(master, session, direction)
        for _ in range(epoch): k.ratchet()
        return k

    # honest records and chain values for every trace (epoch 0)
    K0 = keys()
    recs, chains = [], []
    for tr in traces:
        ch = [chain_init(K0)]; rc = [None]
        for n in range(1, T + 1):
            r, c = seal(K0, n, tr[n], ch[-1]); rc.append(r); ch.append(c)
        recs.append(rc); chains.append(ch)

    def V(arm, ti, i, k=None):
        return Verifier(k or K0, arm, i, traces[ti][i], chains[ti][i])

    # ---- honest behaviour: false rejects, latency, engine statistics
    honest = {}
    for arm in ("B", "Full B+P+D+H"):
        rej, lat = 0, []
        for ti in range(N_TRACES):
            v = V(arm, ti, 0)
            for n in range(1, T + 1):
                t0 = time.perf_counter_ns(); ok, _ = v.receive(recs[ti][n]); lat.append(time.perf_counter_ns() - t0)
                rej += not ok
        lat.sort()
        honest[arm] = {"records": N_TRACES * T, "legitimate_rejected": rej,
                       "verify_us_p50": lat[len(lat) // 2] / 1000, "verify_us_p99": lat[int(len(lat) * .99)] / 1000}
    flips = elig = tot = 0; wp, wq = [], []
    for tr in traces:
        for n in range(1, T + 1):
            for j in NON5:
                fl = tr[n][0][j] != tr[n - 1][0][j]; flips += fl
                elig += (tr[n][1][j] - (DELTA if fl else 0)) < THETA; tot += 1
            wp.append(sum(plain_bits(tr[n][0]))); wq.append(sum(paired_bits(tr[n][0])))
    honest["engine"] = {"pole_flips_per_frame": flips / (N_TRACES * T), "share_of_dimension_frames_below_theta": elig / tot,
                        "hamming_weight_plain_min_max": [min(wp), max(wp)], "hamming_weight_paired_min_max": [min(wq), max(wq)]}
    honest["record_bytes"] = {"B (plain state)": HDR.size + 15 + 548 + 16, "B+CRC": HDR.size + 15 + 548 + 4 + 16,
                              "B+P": HDR.size + 27 + 548 + 16, "B+H (explicit tag)": HDR.size + 15 + 548 + 32 + 16,
                              "Full": HDR.size + 27 + 548 + 32 + 16}
    res["honest"] = honest

    table = []          # rows: (group, scenario, {arm: accepted fraction})

    # ---- network adversary, no key: real records through real verifiers
    def pick():
        return rng.randrange(N_TRACES), rng.randrange(60, T - 2)

    def net(name, attack, arms=NET_ARMS):
        st = rng.getstate(); row = {}
        for arm in arms:
            rng.setstate(st)                           # identical attack sequence for every arm
            row[arm] = sum(attack(arm) for _ in range(N)) / N
        table.append(("network, no key", name, row))

    def a_replay(arm):
        ti, i = pick(); return V(arm, ti, i).receive(recs[ti][rng.randrange(1, i + 1)])[0]

    def a_reorder(arm):
        ti, i = pick(); return V(arm, ti, i).receive(recs[ti][i + 2])[0]

    def a_dup(arm):
        ti, i = pick(); v = V(arm, ti, i); assert v.receive(recs[ti][i + 1])[0]; return v.receive(recs[ti][i + 1])[0]

    def a_forge(arm):
        ti, i = pick()
        r, _ = seal(K0, i + 1, traces[ti][i + 1], chains[ti][i], aead=AESGCMSIV(rng.randbytes(32)))
        return V(arm, ti, i).receive(r)[0]

    def a_bitflip(arm):
        ti, i = pick(); r = bytearray(recs[ti][i + 1]); p = rng.randrange(len(r) * 8); r[p // 8] ^= 1 << (p % 8)
        return V(arm, ti, i).receive(bytes(r))[0]

    K1 = keys(epoch=1)

    def a_stale_epoch(arm):
        ti, i = pick(); r = recs[ti][i + 1]
        if rng.random() < .5: r = r[:26] + struct.pack(">I", 1) + r[30:]      # relabel the epoch field
        return V(arm, ti, i, K1).receive(r)[0]

    K_other, K_refl = keys(session=hashlib.sha3_256(b"session-2").digest()[:16]), keys(direction=2)

    def a_cross(arm):
        ti, i = pick(); src = K_other if rng.random() < .5 else K_refl
        r, _ = seal(src, i + 1, traces[ti][i + 1], chains[ti][i])
        if rng.random() < .5:                                                 # also relabel header to look local
            r = HDR.pack(VERSION, SESSION, 1, SENDER, 0, i + 1) + r[HDR.size:]
        return V(arm, ti, i).receive(r)[0]

    def a_rollback_trusted(arm):
        ti, i = pick(); k = rng.randrange(1, 50); v = V(arm, ti, i)
        v.prev, v.chain = traces[ti][i - k], chains[ti][i - k]                # untrusted state restored, counter is not
        return v.receive(recs[ti][i - k + 1])[0]

    def a_rollback_untrusted(arm):
        ti, i = pick(); k = rng.randrange(1, 50)
        return V(arm, ti, i - k).receive(recs[ti][i - k + 1])[0]              # counter rolled back with everything else

    for nm, fn in [("replay of an old record", a_replay), ("reordered / skipped record", a_reorder),
                   ("duplicate record", a_dup), ("forged record, wrong key", a_forge),
                   ("one bit changed in transit", a_bitflip), ("stale-epoch record after ratchet", a_stale_epoch),
                   ("cross-session or reflected record", a_cross),
                   ("verifier state rolled back, counter in trusted storage", a_rollback_trusted),
                   ("verifier state rolled back, counter NOT trusted", a_rollback_untrusted)]:
        net(nm, fn)

    # ---- faults and key-holding adversaries: evaluated at the check level (record is authentic)
    def crc_of(bits, S, mag):
        return zlib.crc32(bytes(bits) + s_bytes(S, mag))

    def fault_trial(kind):
        ti, n = rng.randrange(N_TRACES), rng.randrange(2, T + 1)
        prev, hon = traces[ti][n - 1], traces[ti][n]
        d = rng.choice(NON5); out = {}
        if kind == "F4":                                # pick a dimension that did not flip honestly
            while hon[0][d] != prev[0][d]: d = rng.choice(NON5)
        for fmt in ("plain", "crc", "paired"):
            trits, S, mag = list(hon[0]), list(hon[1]), hon[2]
            enc = paired_bits if fmt == "paired" else plain_bits
            bits = enc(trits); crc = crc_of(plain_bits(trits), S, mag)
            nb = len(bits) + (32 if fmt == "crc" else 0)
            pos = []
            if kind == "F1": pos = [rng.randrange(nb)]
            elif kind == "F3": pos = rng.sample(range(nb), rng.randint(2, 8))
            elif kind == "F2":
                if fmt == "paired": pos = [2 * d, 2 * d + 1]
                else: pos = [d + sum(1 for x in range(d) if x % 9 == 4)]
            elif kind == "F5": S[rng.randrange(108)] ^= 1 << rng.randrange(33)
            elif kind in ("F4", "K1"):
                dims = [d] if kind == "F4" else rng.sample(NON5, rng.randint(1, 5))
                for x in dims:
                    trits[x] ^= 1
                    if kind == "F4": S[x] = min(ONE, S[x] + DELTA)             # the full flip path ran
                for k in {x // 9 for x in dims}:
                    S[9 * k + 4] = (sum(S[9 * k + i] for i in range(9) if i != 4) + 4) // 8
                bits = enc(trits); crc = crc_of(plain_bits(trits), S, mag)    # every local code recomputed
            elif kind == "F6":                          # tag check skipped: verifier ingests pseudorandom bytes
                bits = [rng.getrandbits(1) for _ in bits]; S = [rng.getrandbits(40) for _ in S]
                mag = rng.getrandbits(64); crc = rng.getrandbits(32)
            for p in pos:
                if p < len(bits): bits[p] ^= 1
                else: crc ^= 1 << (p - len(bits))
            dec = decode_paired(bits) if fmt == "paired" else decode_plain(bits)
            Pd = dec is None
            Cd = fmt == "crc" and crc_of(bits, S, mag) != crc
            frame = None if dec is None else (tuple(dec), tuple(S), mag)
            out[fmt] = (frame != hon, Pd, Cd, True if frame is None else not check_D(prev, frame))
        return out

    def fault(group, name, kind):
        row = {a: 0 for a in ARMS}; harmless = {a: 0 for a in ARMS}
        for _ in range(N):
            o = fault_trial(kind)
            for a, c in ARMS.items():
                harmful, Pd, Cd, Dd = o["paired" if "P" in c else "crc" if "C" in c else "plain"]
                det = ("P" in c and Pd) or ("C" in c and Cd) or ("D" in c and Dd)
                row[a] += harmful and not det; harmless[a] += not harmful
        table.append((group, name, {a: v / N for a, v in row.items()}))
        return {a: v / N for a, v in harmless.items()}

    g = "fault inside the trusted boundary (record still authenticates)"
    res["harmless_fault_share"] = {
        "single bit": fault(g, "one random stored state bit flips", "F1"),
        "burst": fault(g, "2-8 random stored state bits flip", "F3")}
    fault(g, "one dimension's stored pole inverts (both pair bits)", "F2")
    fault(g, "one bit flips in a stored stability value", "F5")
    fault(g, "computation fault: illegal flip, all codes recomputed", "F4")
    fault(g, "tag check skipped, verifier ingests garbage", "F6")
    fault("stolen key", "forger rewrites 1-5 poles in one frame", "K1")

    # ---- stolen key, adaptive forger who knows the rule: how many frames to flip one chosen pole?
    def obs_fix(cur, trits):
        for k in range(12): trits[9 * k + 4] = expected_obs(cur, k)

    walk, early_rejected, early_tried = [], 0, 0
    for _ in range(1000):
        ti, n = rng.randrange(N_TRACES), rng.randrange(2, T); cur = traces[ti][n]; d = rng.choice(NON5); frames = 0
        while True:
            frames += 1
            trits, S = list(cur[0]), list(cur[1]); obs_fix(cur, trits)
            can = S[d] - B_DN < THETA
            if not can:                                  # try to flip anyway: must be refused
                t2, S2 = trits[:], S[:]; t2[d] ^= 1; S2[d] = THETA - 1 + DELTA; k = d // 9
                S2[9 * k + 4] = (sum(S2[9 * k + i] for i in range(9) if i != 4) + 4) // 8
                early_tried += 1; early_rejected += not check_D(cur, (tuple(t2), tuple(S2), cur[2]))
                S[d] -= B_DN - EPS
            else:
                trits[d] ^= 1; S[d] = min(S[d], THETA - 1) + DELTA
            k = d // 9; S[9 * k + 4] = (sum(S[9 * k + i] for i in range(9) if i != 4) + 4) // 8
            new = (tuple(trits), tuple(S), cur[2])
            assert check_D(cur, new), "forger's legal step was refused"
            cur = new
            if can: break
        walk.append(frames)
    walk.sort()
    res["adaptive_forger_frames_to_flip_one_pole"] = {
        "trials": 1000, "baseline_frames": 1, "with_D_min": walk[0], "with_D_median": walk[500], "with_D_p90": walk[900],
        "with_D_max": walk[-1], "share_done_in_one_frame": sum(w == 1 for w in walk) / 1000,
        "early_flip_attempts": early_tried, "early_flip_attempts_refused": early_rejected, "eventually_accepted": 1.0}

    # ---- cloned state: two writers with the same keys and state, different futures
    fork = {a: [0, 0, 0] for a in NET_ARMS}; FT = 300
    for t in range(FT):
        th = QF.Thruster(seed_for(f"fork{t}"), engine="v3"); i = rng.randrange(20, 120)
        ch = chain_init(K0)
        for n in range(1, i + 1):
            th.update(); ch = chain_next(K0, ch, n, body_of(snapshot(th)))
        base = snapshot(th)
        clone = copy.deepcopy(th); clone.rng.s = seed_for(f"clone{t}")
        for D in clone.densities:
            for dm in D.dims: dm.rng = clone.rng
        clone.update(); rC, _ = seal(K0, i + 1, snapshot(clone), ch)
        th.update(); rL1, chL = seal(K0, i + 1, snapshot(th), ch)
        th.update(); rL2, _ = seal(K0, i + 2, snapshot(th), chL)
        for a in NET_ARMS:
            v = Verifier(K0, a, i, base, ch)
            for slot, r in enumerate((rC, rL1, rL2)): fork[a][slot] += v.receive(r)[0]
    table.append(("cloned device (keys + state)", "clone's first record accepted", {a: fork[a][0] / FT for a in NET_ARMS}))
    table.append(("cloned device (keys + state)", "then the real device's next record is also accepted (two writers merge silently)",
                  {a: fork[a][2] / FT for a in NET_ARMS}))
    res["fork_trials"] = FT

    # ---- crash / restart nonce hygiene (identical for every arm; Q216D plays no part)
    reuse = {"resume from last persisted counter": 0, "new epoch on every restart": 0}
    for _ in range(N):
        seq = rng.randrange(1, 10**6)                    # crash after sending `seq`, before persisting it
        used = {(0, seq)}
        reuse["resume from last persisted counter"] += (0, (seq - 1) + 1) in used
        reuse["new epoch on every restart"] += (1, 1) in used
    res["crash_restart_key_nonce_reuse_of_%d" % N] = reuse

    res["table"] = [{"group": g_, "scenario": s, "accepted": r} for g_, s, r in table]
    res["runtime_s"] = round(time.time() - t_start, 1)
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "guard_results.json"), "w") as f: json.dump(res, f, indent=1)
    with open(os.path.join(outdir, "guard_table.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["group", "scenario"] + list(ARMS))
        for g_, s, r in table: w.writerow([g_, s] + [("" if a not in r else f"{r[a]:.4f}") for a in ARMS])
    return res


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(json.dumps({k: v for k, v in r.items() if k != "table"}, indent=1))
    for row in r["table"]:
        print(f"[{row['group']}] {row['scenario']}\n    " + "  ".join(f"{a}={v:.3f}" for a, v in row["accepted"].items()))
