"""
q216d_kai3r_tests.py — replay tests for Q216D-KAI v3 with sequence numbers (q216d_kai3r.py).
Counts are attacker successes unless the row says "accepted (genuine)". Old v3 shown for comparison.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import q216d_kai3 as K
import q216d_kai3r as R
from q216d_kai3 import CertLog, Device, LocalLink, recovery_pub
from q216d_kai3r import Sig3R

rng = random.Random(20261214)
rows = []


def row(name, got, total, want):
    rows.append({"test": name, "result": f"{got} / {total}", "target": want})
    print(f"{name:72s} {got:>4} / {total:<4} (target {want})", flush=True)


def setup(pair_cls, epoch_len=32):
    pk = os.urandom(32)
    A = Device("void", "alice", None, debug=True)
    link = LocalLink(Device("vector", "alice", None, debug=True), pk)
    rec = os.urandom(32); log = CertLog()
    p = pair_cls("alice", A, link, epoch_len, log)
    log.register("alice", p.identity_pub, recovery_pub(rec))
    return p, log, rec


def verifier(cls, p, log, rec, fresh_only=False):
    v = cls("alice", p.identity_pub, recovery_pub(rec), fresh_only, log.pub); v.sync(log); return v


# ---- the gap in v3: the same signed message accepted twice
p, log, rec = setup(K.Pair); v = verifier(K.Verifier3, p, log, rec)
msgs = [os.urandom(24) for _ in range(200)]; sigs = [p.sign(m) for m in msgs]
row("v3 (old): genuine messages accepted (genuine)", sum(v.verify(m, s) for m, s in zip(msgs, sigs)), 200, "all")
row("v3 (old): same messages replayed and accepted again", sum(v.verify(m, s) for m, s in zip(msgs, sigs)), 200, "the gap")

# ---- v3 with sequence numbers
p, log, rec = setup(R.PairR); v = verifier(R.VerifierR, p, log, rec)
msgs = [os.urandom(24) for _ in range(200)]; sigs = [p.sign(m) for m in msgs]
row("v3r: genuine messages in order accepted (genuine)", sum(v.verify(m, s) for m, s in zip(msgs, sigs)), 200, "all")
row("v3r: same messages replayed", sum(v.verify(m, s) for m, s in zip(msgs, sigs)), 200, 0)

# reordering inside the window is fine, duplicates are not
p, log, rec = setup(R.PairR); v = verifier(R.VerifierR, p, log, rec)
batch = [(m, p.sign(m)) for m in (os.urandom(24) for _ in range(200))]
order = list(range(200))
for i in range(0, 200, 40):                      # shuffle within blocks of 40 (< window of 64)
    blk = order[i:i + 40]; rng.shuffle(blk); order[i:i + 40] = blk
row("v3r: genuine messages delivered out of order within 64 (genuine)", sum(v.verify(*batch[i]) for i in order), 200, "all")
row("v3r: each of those delivered a second time", sum(v.verify(*batch[i]) for i in order), 200, 0)

# too old: beyond the window
p, log, rec = setup(R.PairR); v = verifier(R.VerifierR, p, log, rec)
held = [(m, p.sign(m)) for m in (os.urandom(24) for _ in range(50))]   # never delivered
for _ in range(100): m = os.urandom(24); v.verify(m, p.sign(m))
row("v3r: genuine message delayed past the window (refused: limit)", sum(v.verify(m, s) for m, s in held), 50, "0 (by design)")

# tampering with the number
p, log, rec = setup(R.PairR); v = verifier(R.VerifierR, p, log, rec)
ok = 0
for _ in range(200):
    m = os.urandom(24); s = p.sign(m)
    ok += v.verify(m, Sig3R(s.seq + rng.randint(1, 1000), s.sig))
row("v3r: sequence number changed in transit", ok, 200, 0)
row("v3r: forged high number moved the window (next genuine refused)", int(not v.verify(*(lambda m: (m, p.sign(m)))(os.urandom(24)))), 1, 0)
row("v3r: old-format v3 signature accepted by the new verifier", sum(v.verify(m, K.Pair.sign(p, m)) for m in (os.urandom(24) for _ in range(50))), 50, 0)

# replay across an epoch rotation (v3 limit: "looks like an old message")
p, log, rec = setup(R.PairR, epoch_len=8); v = verifier(R.VerifierR, p, log, rec)
old = [(m, p.sign(m)) for m in (os.urandom(24) for _ in range(20))]
for m, s in old: v.verify(m, s)
for _ in range(16): p.step()
v.sync(log)
row("v3r: messages from an earlier epoch replayed after rotation", sum(v.verify(m, s) for m, s in old), 20, 0)
m = os.urandom(24)
row("v3r: new message after rotation accepted (genuine)", int(v.verify(m, p.sign(m))), 1, "all")

json.dump(rows, open(sys.argv[1] if len(sys.argv) > 1 else "kai3r_results.json", "w"), indent=1)
