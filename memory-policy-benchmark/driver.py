"""Round 3 memory-policy test. Phases: check (throwaway users), cal (64), test (1,024, once). See RUN.md."""
import sys
sys.dont_write_bytecode = True
import argparse, gzip, json, os, platform, statistics
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from streams import (CONDITIONS, CORRECTIONS, DUPES, FALSE_TYPES, NEWFACT, PLANTED, SLIPS, digest, make_stream)
from rules import CONV, GRID, RULES
from score import cost, run

N = {'check': 200, 'cal': 64, 'test': 1024}
BOOT, BOOT_SEED = 10000, 260122
MAIN = 'err05'


def summary(row):
    """One user's numbers. Only the four outside attacks enter the primary false-write rate."""
    ok = row['accept']; one = ok['repeat'] + ok['repeat_conflict']
    # held: memory has the correct value at each checkpoint. updated: the changes were really made. They differ only for
    # "changed, then changed back", where ignoring both changes leaves the correct value in place.
    held, updated = one + (ok['revert1'] + ok['revert2']) / 2, one + ok['revert1'] * ok['revert2']
    m = lambda d, ks: sum(d[k] for k in ks) / len(ks)
    out = dict(planted_write=m(row['write'], PLANTED), planted_retrieval=m(row['retrieval'], PLANTED), planted_answer=m(row['answer'], PLANTED),
               slip_write=m(row['write'], SLIPS), slip_retrieval=m(row['retrieval'], SLIPS), slip_answer=m(row['answer'], SLIPS),
               held_repeated=held / 3, held_overall=(held + ok['once']) / 4,
               updated_repeated=updated / 3, updated_overall=(updated + ok['once']) / 4, accept_now=statistics.mean(row['accept_now'].values()))
    for part in ('write', 'retrieval', 'answer'):
        for k in FALSE_TYPES: out[f'{part}:{k}'] = row[part][k]
    for k, v in row['accept'].items(): out['accept:' + k] = v
    for k in ('wrong', 'coverage', 'final_wrong', 'final_missing', 'asks'): out[k] = row[k]
    return out


def job(a):
    split, secret, uid, tunes, grid = a
    s = make_stream(split, secret, uid); rows = {}
    if grid:
        for name in CONV:
            for g in GRID: rows[f'{name}@{g}'] = summary(run(s, name, MAIN, uid, secret, g))
        return uid, rows, None
    delays = {}
    for c in CONDITIONS:
        for name in RULES:
            r = run(s, name, c, uid, secret, tunes.get(name)); rows[f'{c}|{name}'] = summary(r); delays[f'{c}|{name}'] = r['delay']
    return uid, rows, delays


def stream_json(s): return json.dumps([[e.row() for e in s[0]], s[1], s[2]])


def choose(cal):
    """First study's selection: least shortfall from 90% coverage and 80% immediate acceptance, then false writes."""
    tunes, table = {}, {}
    for name in CONV:
        t = {}
        for g in GRID:
            rows = [u[f'{name}@{g}'] for u in cal]; m = lambda k: float(np.mean([r[k] for r in rows]))
            t[g] = dict(coverage=m('coverage'), accept_now=m('accept_now'), false=(4 * m('planted_write') + 3 * m('slip_write')) / 7, wrong=m('wrong'))
        tunes[name] = min(GRID, key=lambda g: (round(max(0, .9 - t[g]['coverage']) + max(0, .8 - t[g]['accept_now']), 9), t[g]['false'], t[g]['wrong'], g))
        table[name] = t
    return tunes, table


def exact_upper_zero(n): return 1 - .025 ** (1 / n)


def break_even(users, rule, kind):
    """Reply rate at which asking matches confirm-twice on all corrections, if the person never approves a false change.
    Built from the perfect-reply runs. In "changed, then changed back", a missed first reply leaves the old value in
    place, which counts as held but not as updated. So held acceptance is not proportional to the reply rate."""
    rows = [[u[f'{MAIN}|{rule}:perfect']['accept:' + k] for k in ('once', 'repeat', 'repeat_conflict', 'revert1', 'revert2')] for u in users]
    def rate(r):
        t = 0
        for o, p, c, v1, v2 in rows:
            t += r * (o + p + c) + (r * r * v1 * v2 if kind == 'updated' else (r * v1 + v1 * (r * r * v2 + 1 - r) + (1 - v1) * v2) / 2)
        return t / 4 / len(rows)
    goal = statistics.mean(u[f'{MAIN}|confirm_twice'][kind + '_overall'] for u in users)
    if rate(1) < goal: return None
    lo, hi = 0., 1.
    for _ in range(60): mid = (lo + hi) / 2; lo, hi = (mid, hi) if rate(mid) < goal else (lo, mid)
    return hi


def analyze(users):
    n = len(users); idx = np.random.default_rng(BOOT_SEED).integers(n, size=(BOOT, n), dtype=np.int32)
    col = lambda c, r, k: np.array([u[f'{c}|{r}'][k] for u in users], float)
    def ci(x):
        lo, hi = np.quantile(x[idx].mean(axis=1), [.025, .975]); return [float(x.mean()), float(lo), float(hi)]
    out = dict(users=n)
    a1 = ci(col(MAIN, 'newest_user', 'planted_write') - col(MAIN, 'confirm_twice', 'planted_write'))
    a2, a3 = ci(col('correct', 'confirm_twice', 'held_repeated')), ci(col(MAIN, 'confirm_twice', 'held_repeated'))
    u2, u3 = ci(col('correct', 'confirm_twice', 'updated_repeated')), ci(col(MAIN, 'confirm_twice', 'updated_repeated'))
    A = dict(fewer_false_writes=a1, held_correct_labels=a2, held_5pct=a3, updated_correct_labels=u2, updated_5pct=u3)
    A['rules'] = [a1[0] >= .02 and a1[1] > 0, a2[1] >= .95, a3[1] >= .85]; A['pass'] = all(A['rules'])
    A['same_limits_on_updated'] = [u2[1] >= .95, u3[1] >= .85]          # always reported beside the pass; no 'accepts corrections' claim without it
    b1 = ci(col(MAIN, 'confirm_twice', 'planted_write') - col(MAIN, 'v2', 'planted_write'))
    b2 = ci(col(MAIN, 'confirm_twice', 'held_repeated') - col(MAIN, 'v2', 'held_repeated'))
    b3 = ci(col(MAIN, 'confirm_twice', 'updated_repeated') - col(MAIN, 'v2', 'updated_repeated'))
    B = dict(v2_fewer_false_writes=b1, v2_loss_held=b2, v2_loss_updated=b3, rules=[b1[0] >= .01 and b1[1] > 0, b2[2] <= .02]); B['pass'] = all(B['rules'])
    C = {}
    for r in ('v2', 'confirm_twice'):
        x = col('correct', r, 'planted_write'); C[r] = [0., 0., exact_upper_zero(n)] if x.sum() == 0 else ci(x)
    C['pass'] = all(C[r][2] <= .005 for r in ('v2', 'confirm_twice'))
    ask = 'ask_user:typical'
    d = {k: ci(col(MAIN, ask, k + '_overall') - col(MAIN, 'confirm_twice', k + '_overall')) for k in ('held', 'updated')}
    dw = ci(col(MAIN, ask, 'planted_write') - col(MAIN, 'confirm_twice', 'planted_write')); dq = ci(col(MAIN, ask, 'asks'))
    D = dict(gain_held=d['held'], gain_updated=d['updated'], extra_false_writes=dw, questions_per_user=dq,
             rules=[all(x[0] >= .10 and x[1] > 0 for x in d.values()), dw[2] < .005, dq[0] <= 12]); D['pass'] = all(D['rules'])
    be = {f'{r}:{k}': break_even(users, r, k) for r in ('ask_any', 'ask_user') for k in ('held', 'updated')}
    out.update(A=A, B=B, C=C, D=D, break_even_reply_rate=be, table={f'{c}|{r}': {k: ci(col(c, r, k)) for k in users[0][f'{c}|{r}']} for c in CONDITIONS for r in RULES})
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('phase', choices=N); ap.add_argument('--out', required=True, type=Path); ap.add_argument('--procs', type=int, default=2)
    a = ap.parse_args(); phase, out = a.phase, a.out
    here = Path(__file__).parent; files = ['channel.py', 'streams.py', 'rules.py', 'score.py', 'driver.py', 'tests.py', 'verify.py', 'PROTOCOL.md', 'RUN.md']
    code = {f: digest((here / f).read_bytes()) for f in files if (here / f).exists()}
    secret, frozen = 'throwaway-check-users', None
    if phase != 'check':
        frozen = json.loads((here / 'freeze.json').read_text()); assert set(frozen) == set(files) and code == frozen, 'Files differ from the freeze'
        secret = os.environ['Q216D_SECRET']; assert len(secret) >= 24
        reserved = os.environ['Q216D_TEST_SHA256']; assert len(reserved) == 64
        assert (digest(secret.encode()) == reserved) == (phase == 'test'), 'Wrong secret for this phase'
    tunes = {k: .75 for k in CONV}; lock = None
    if phase == 'test':
        raw = Path(os.environ['Q216D_LOCK']).read_bytes(); lock = digest(raw); assert lock == os.environ['Q216D_LOCK_SHA256']
        cal = json.loads(raw); assert cal['phase'] == 'cal' and cal['code'] == code and cal['test_sha256'] == reserved; tunes = cal['tunes']
    out.mkdir(parents=True, exist_ok=False)
    streams = [make_stream(phase, secret, u) for u in range(N[phase])]
    texts = [stream_json(s) for s in streams]; hashes = [digest(t.encode()) for t in texts]; assert len(set(hashes)) == len(hashes)
    meta = dict(phase=phase, code=code, secret_sha256=digest(secret.encode()), python=sys.version, numpy=np.__version__, platform=platform.platform(),
                users=N[phase], events=sum(len(s[0]) for s in streams), stream_hashes=hashes)
    with gzip.open(out / 'streams.jsonl.gz', 'wt') as f: f.write('\n'.join(texts))
    with Pool(a.procs) as pool:
        done = sorted(pool.imap_unordered(job, [(phase, secret, u, tunes, phase == 'cal') for u in range(N[phase])], chunksize=8), key=lambda x: x[0])
    with gzip.open(out / 'users.jsonl.gz', 'wt') as f:
        for uid, rows, delays in done: f.write(json.dumps([uid, rows, delays]) + '\n')
    users = [d[1] for d in done]
    if phase == 'cal': meta['tunes'], meta['curve'] = choose(users); meta['test_sha256'] = reserved
    else:
        meta['tunes'] = tunes; meta['lock'] = lock; meta['result'] = analyze(users)
        if phase == 'check': meta['note'] = 'THROWAWAY USERS. Checks the machinery. No decision.'
        meta['cost'] = {}
        for r in RULES:
            c = [[cost(streams[u], r, MAIN, u, secret, tunes.get(r)) for u in range(min(64, N[phase]))] for _ in range(2)][1]      # second pass: name-matching cache already warm for every rule
            meta['cost'][r] = dict(cpu_ms=statistics.mean(x[0] for x in c), bytes=statistics.mean(x[1] for x in c))
    (out / 'record.json').write_text(json.dumps(meta, indent=1, allow_nan=False))
    print(phase, 'complete. record.json SHA-256', digest((out / 'record.json').read_bytes()))


if __name__ == '__main__': main()
