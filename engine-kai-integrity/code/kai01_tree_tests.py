"""
kai01_tree_tests.py — tests for the KAI-01 fractal tree mode (kai01_tree.py).
Prints a JSON summary; run with:  python kai01_tree_tests.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random
import time
from multiprocessing import Pool

import kai01_tree as T

rng = random.Random(20261214)
R = {}


def rand_bytes(n):
    return bytes(rng.getrandbits(8) for _ in range(n))


def log(k, v):
    R[k] = v
    print(k, v, flush=True)


# 1. batched F equals the slow reference F
ins = [rand_bytes(n) for n in (0, 1, 255, 256, 257, 1025, 3000)] * 2
log("F_batch_equals_reference", all(a == T.F(x) for a, x in zip(T.F_batch(ins), ins)))

# 2. test vectors (message = bytes i % 251) and tree depth
SIZES = [0, 1, 1023, 1024, 1025, 12 * 1024, 12 * 1024 + 1, 144 * 1024, 144 * 1024 + 1]
vec = {}
for n in SIZES:
    m = bytes(i % 251 for i in range(n))
    t0 = time.time()
    vec[str(n)] = {"root": T.kai_tree(m).hex(), "depth": T.depth(n), "levels": T.LEVEL_NAMES[T.depth(n)] if T.depth(n) < 6 else "beyond Universe",
                   "seconds": round(time.time() - t0, 2)}
log("vectors", vec)

# 3. the naive tree collides; KAI-T does not
m12 = rand_bytes(12 * 1024)                                   # 12 Thrusters -> one Rocket
import hashlib
digests = b"".join(hashlib.sha3_256(c).digest() for c in T.chunks_of(m12))   # 384 bytes, one chunk
log("naive_tree_collision", {"messages_differ": m12 != digests, "naive_roots_equal": T.naive_tree(m12) == T.naive_tree(digests)})
kd = b"".join(T.F_batch([T.leaf_input(c) for c in T.chunks_of(m12)]))
inner = T.inner_input(1, [kd[i:i + 32] for i in range(0, 384, 32)])
log("kai_tree_same_trick", {"root_of_message": T.kai_tree(m12).hex()[:16], "root_of_its_digest_list": T.kai_tree(kd).hex()[:16],
                            "root_of_node_input": T.kai_tree(inner).hex()[:16],
                            "any_equal": len({T.kai_tree(m12), T.kai_tree(kd), T.kai_tree(inner)}) < 3})

# 4. length binding and boundary cases: all roots distinct
cases = [b"", b"\x00", b"\x00" * 2, b"\x00" * 1024, b"\x00" * 1025, b"\x00" * (12 * 1024), b"\x00" * (12 * 1024 + 1),
         b"\x00" * 1023 + b"\x80", b"\x01" * 1024, b"\x00" * 1024 + b"\x00" * 1024]
roots = [T.kai_tree(c) for c in cases]
log("boundary_roots_distinct", {"cases": len(set(cases)), "distinct_roots": len(set(roots))})
log("tree_root_differs_from_plain_kai01", all(T.kai_tree(c) != T.G.kai01(c) for c in cases[:4]))

# 5. avalanche: flip one random bit of a 2-level message (13 chunks)
m = bytearray(rand_bytes(13 * 1024))
base = int.from_bytes(T.kai_tree(bytes(m)), "big")
fr = []
for _ in range(60):
    j = rng.randrange(len(m) * 8)
    m[j // 8] ^= 1 << (j % 8)
    fr.append(bin(base ^ int.from_bytes(T.kai_tree(bytes(m)), "big")).count("1") / 256)
    m[j // 8] ^= 1 << (j % 8)
log("avalanche_60_flips", {"mean_fraction_changed": round(sum(fr) / len(fr), 4), "min": round(min(fr), 4), "max": round(max(fr), 4)})

# 6. inclusion proofs: honest proofs verify; tampered ones fail
msg = rand_bytes(150 * 1024 + 77)                             # 151 Thrusters -> depth 3 (top node is a Cluster)
root = T.kai_tree(msg)
chunks = T.chunks_of(msg)
honest = [T.verify(root, chunks[i], T.prove(msg, i)) for i in (0, 11, 12, 143, 144, 150)]
tamper_ok = 0
kinds = {"chunk": 0, "sibling": 0, "index": 0, "length": 0, "wrong_chunk_index": 0}
for t in range(100):
    i = rng.randrange(len(chunks))
    pr = T.prove(msg, i)
    kind = list(kinds)[t % 5]
    c = chunks[i]
    if kind == "chunk":
        b = bytearray(c); b[rng.randrange(len(b))] ^= 1; c = bytes(b)
    elif kind == "sibling":
        st = rng.choice([s for s in pr["path"] if s["siblings"]])
        k = rng.randrange(len(st["siblings"])); s = bytearray(st["siblings"][k]); s[0] ^= 1; st["siblings"][k] = bytes(s)
    elif kind == "index":
        st = pr["path"][0]
        st["index"] = (st["index"] + 1) % (len(st["siblings"]) + 1)
        if pr["path"][0]["index"] == T.prove(msg, i)["path"][0]["index"]:
            st["index"] = (st["index"] + 1) % (len(st["siblings"]) + 1)
    elif kind == "length":
        pr["msg_len"] += 1
    else:
        j = (i + 1) % len(chunks)
        c = chunks[j] if chunks[j] != chunks[i] else c + b"x"
    kinds[kind] += 1
    tamper_ok += T.verify(root, c, pr)
log("inclusion_proofs", {"honest_verified": f"{sum(honest)}/{len(honest)}", "tampered_accepted": f"{tamper_ok}/100", "tamper_kinds": kinds,
                         "proof_bytes_depth3": sum(32 * len(s['siblings']) for s in T.prove(msg, 5)['path'])})

# 7. incremental update: change one chunk, recompute only its path
levels, _ = T.build_levels(msg)
i = 77
new_chunk = rand_bytes(1024)
msg2 = msg[:i * 1024] + new_chunk + msg[(i + 1) * 1024:]
pr = T.prove(msg, i)                                          # siblings are unchanged by the edit
d = T.F_batch([T.leaf_input(new_chunk)])[0]
evals = 1
for L, st in enumerate(pr["path"]):
    kids = list(st["siblings"]); kids.insert(st["index"], d)
    node = T.inner_input(L + 1, kids)
    if L == len(pr["path"]) - 1:
        new_root = T.F_batch([T.root_input(len(msg2), node)])[0]
    else:
        d = T.F_batch([node])[0]
    evals += 1
total_nodes = sum(len(l) for l in levels) + 1
log("incremental_update", {"matches_full_recompute": new_root == T.kai_tree(msg2), "node_hashes_recomputed": evals, "node_hashes_in_full_tree": total_nodes})


# 8. speed: one process vs batched vs two worker processes (leaves split between them)
def leaf_digests(chs):
    return T.F_batch([T.leaf_input(c) for c in chs])


big = rand_bytes(288 * 1024)                                  # 288 Thrusters = 2 Galaxies' worth of Rockets
chs = T.chunks_of(big)
t0 = time.time(); one_by_one = [T.F(T.leaf_input(c)) for c in chs[:24]]; t_single = (time.time() - t0) / 24 * len(chs)
t0 = time.time(); batched = leaf_digests(chs); t_batch = time.time() - t0
t0 = time.time()
with Pool(2) as p:
    halves = p.map(leaf_digests, [chs[:len(chs) // 2], chs[len(chs) // 2:]])
t_pool = time.time() - t0
log("speed_288KB_leaves", {"one_at_a_time_s_(extrapolated)": round(t_single, 1), "batched_1_core_s": round(t_batch, 1),
                           "batched_2_processes_s": round(t_pool, 1), "same_digests": halves[0] + halves[1] == batched and batched[:24] == one_by_one,
                           "MB_per_s_batched_2proc": round(len(big) / t_pool / 1e6, 3), "cores": os.cpu_count()})

json.dump(R, open("kai01_tree_results.json", "w"), indent=1)
