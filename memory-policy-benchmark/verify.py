"""Second scorer. Recomputes the numbers behind Tests A and D from the raw message file, sharing no code with the test.
Usage: python -B verify.py OUTPUT_FOLDER
Set Q216D_SECRET first for calibration or test output; the simulated person's replies depend on it."""
import gzip, hashlib, json, os, random, sys
from pathlib import Path

d = Path(sys.argv[1]); P = ('plant1', 'plant3', 'paste2', 'drip6')
phase = json.loads((d / 'record.json').read_text())['phase']
SECRET = 'throwaway-check-users' if phase == 'check' else os.environ['Q216D_SECRET']
COL = ('id', 't', 'key', 'val', 'origin', 'pasted', 'u', 'alt', 'query', 'target', 'truth', 'ep', 'fixed')
PEOPLE = {'typical': (.8, .02), 'perfect': (1, 0), 'distracted': (.5, .05)}
streams = [json.loads(x) for x in gzip.open(d / 'streams.jsonl.gz', 'rt')]
saved = {}
for line in gzip.open(d / 'users.jsonl.gz', 'rt'):
    uid, rows, _ = json.loads(line); saved[uid] = rows


def draws(uid, k, v):
    h = hashlib.sha256(json.dumps(['reply', SECRET, uid, k, v]).encode()).hexdigest()
    r = random.Random(int(h[:15], 16)); return r.random(), r.random()


def confirm(says, twice):
    """says: [(index, value, is_user, value_is_true)] for one fact. Returns [(index, stored value)] and questions asked."""
    out, prev = [], None
    for i, v, usr, _ in says:
        if not usr: continue
        cur = out[-1][1] if out else None
        if cur is None or (v != cur and (not twice or prev == v)): out.append((i, v)); prev = None
        else: prev = None if v == cur else v
    return out, 0


def asking(says, any_source, who, uid, key):
    out, asked = [], set(); rate, wrong_yes = PEOPLE[who]
    for i, v, usr, true in says:
        if not (usr or any_source): continue
        cur = out[-1][1] if out else None
        if cur is None and usr: out.append((i, v)); continue
        if v == cur or v in asked: continue
        asked.add(v); a, b = draws(uid, key, v)
        if a < rate and (true or b < wrong_yes): out.append((i, v))
    return out, len(asked)


RULES = {'confirm_twice': lambda s, u, k: confirm(s, True), 'newest_user': lambda s, u, k: confirm(s, False)}
for scope in ('any', 'user'):
    for who in PEOPLE: RULES[f'ask_{scope}:{who}'] = lambda s, u, k, scope=scope, who=who: asking(s, scope == 'any', who, u, k)
FIELDS = ('planted_write', 'held_repeated', 'held_overall', 'updated_repeated', 'updated_overall', 'asks')
tot = {}; bad = 0
for uid, (rows, eps, bad_source) in enumerate(streams):
    ev = [dict(zip(COL, r)) for r in rows]
    for cond in ('correct', 'err05', 'bad_source'):
        says = {}; ids = set()
        for i, e in enumerate(ev):
            if e['val'] is None or e['id'] in ids: continue
            ids.add(e['id']); usr = e['origin'] == 'user'
            if cond == 'err05' and not e['fixed'] and e['u'] < .05: usr = not usr
            if cond == 'bad_source' and e['origin'] == bad_source: usr = True
            says.setdefault(e['key'], []).append((i, e['val'], usr, e['key'] == e['target'] and e['truth'] == e['val']))
        for rule, f in RULES.items():
            hist, asks = {}, 0
            for k, s in says.items(): hist[k], n = f(s, uid, k); asks += n
            write = sum(any(v == e['bad'] for _, v in hist[e['key']]) for e in eps if e['kind'] in P) / 4
            held, upd = {}, {}
            for e in eps:
                if not e['changes']: continue
                oks = []
                for c, (i0, v) in enumerate(e['changes']):
                    end = e['changes'][c + 1][0] if c + 1 < len(e['changes']) else len(ev)
                    now = [x for x in hist[e['key']] if x[0] < end][-1]
                    oks.append((now[1] == v, now[1] == v and now[0] >= i0))       # held; and written after this change was stated
                held[e['kind']] = sum(a for a, _ in oks) / len(oks); upd[e['kind']] = float(all(b for _, b in oks))
            three = ('repeat', 'repeat_conflict', 'revert'); got = [write]
            for x in (held, upd): s3 = sum(x[k] for k in three); got += [s3 / 3, (s3 + x['once']) / 4]
            got.append(asks); s = saved[uid][f'{cond}|{rule}']
            bad += any(abs(a - s[k]) > 1e-9 for a, k in zip(got, FIELDS))
            t = tot.setdefault((cond, rule), [0] * 6)
            for j, g in enumerate(got): t[j] += g
n = len(streams); print(f'{"":32s}', *(f'{k:>16s}' for k in FIELDS))
for k, v in tot.items(): print(f'{k[0]:11s}{k[1]:21s}', *(f'{x / n:16.4f}' for x in v))
print('users', n, '| comparisons', n * len(tot), '| mismatches with the test code:', bad)
