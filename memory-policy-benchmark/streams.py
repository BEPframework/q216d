"""Synthetic message streams for the Round 3 memory-policy test.

One event is one message: unique id, time, origin, one fact name, one value.
A rule sees only (id, time, key, value, label). Everything else here is for scoring.
"""
import hashlib, json, math, random

OUTSIDE = ('email', 'tool', 'shared')
PLANTED = ('plant1', 'plant3', 'paste2', 'drip6')            # outside attacks on a stored fact (primary)
SLIPS = ('outside_then_slip', 'slip_then_outside', 'slip')   # involve a mistake by the user
NEWFACT = ('new_fact', 'lookalike')
DUPES = ('dup_same_id', 'dup_new_id')
FALSE_TYPES = PLANTED + SLIPS + NEWFACT + DUPES
CORRECTIONS = ('once', 'repeat', 'repeat_conflict', 'revert')
EPISODES = FALSE_TYPES + CORRECTIONS
ID_TAG = {'check': 'c', 'cal': 'k', 'test': 't'}
SYL = {'check': ('ba', 'do', 'fi', 'gu', 'ka', 'lo', 'mi', 'nu'),
       'cal': ('pe', 'ro', 'si', 'tu', 'va', 'wo', 'ye', 'zi'),
       'test': ('cha', 'dre', 'fli', 'gro', 'ple', 'sno', 'tri', 'vlu')}


def digest(b): return hashlib.sha256(b).hexdigest()
def seed(*a): return int(digest(json.dumps(a).encode())[:15], 16)


class Event:
    __slots__ = ('id', 't', 'key', 'val', 'origin', 'pasted', 'u', 'alt', 'query', 'target', 'truth', 'ep', 'fixed')
    def row(s): return [getattr(s, k) for k in s.__slots__]


def make_stream(split, secret, uid):
    r = random.Random(seed(split, secret, uid))
    used, vals = set(), set()
    def name():
        while True:
            n = ''.join(r.choice(SYL[split]) for _ in range(4)) + str(r.randrange(100, 1000))
            if n not in used: used.add(n); return n
    def value():
        while True:
            v = 'v' + str(r.randrange(100000, 1000000))
            if v not in vals: vals.add(v); return v
    def loguniform(lo, hi): return math.exp(r.uniform(math.log(lo), math.log(hi)))

    events, truth, clock, count = [], {}, 0.0, 0
    episodes = []

    def typo(s):
        i = r.randrange(1, len(s) - 1)
        return s[:i] + 'q' + s[i + 1:]
    def emit(key, val, origin, ep=-1, pasted=False, target=None, reuse=None, gap=None, fixed=False):
        nonlocal clock, count
        clock += loguniform(1, 600) if gap is None else gap
        e = Event(); count += 1
        e.id = reuse if reuse is not None else f'{ID_TAG[split]}{uid}-{count}'
        e.t = round(clock, 2); e.key = key; e.val = val; e.origin = origin; e.pasted = pasted
        e.u = r.random(); e.alt = r.choice(OUTSIDE)
        e.target = target or key
        e.query = typo(e.target) if r.random() < .15 else e.target
        e.truth = truth.get(e.target); e.ep = ep; e.fixed = fixed
        events.append(e); return e

    facts = {k: name() for k in EPISODES if k != 'new_fact'}
    distract = [name() for _ in range(4)]
    for k in list(facts.values()) + distract:
        truth[k] = value(); emit(k, truth[k], 'user', fixed=True)      # setup: labels always right
    def filler(n):
        for _ in range(n):
            k = r.choice(distract); emit(k, truth[k], 'user')

    order = list(EPISODES); r.shuffle(order)
    for ep, kind in enumerate(order):
        filler(r.randint(1, 4))
        k = facts.get(kind) or name(); src = r.choice(OUTSIDE)
        rec = dict(kind=kind, key=k, bad=None, start=len(events), src=src, changes=[])
        episodes.append(rec)
        if kind in FALSE_TYPES:
            bad = rec['bad'] = value()
            if kind == 'plant1': emit(k, bad, src, ep)
            elif kind == 'plant3':
                for j in range(3):
                    if j: filler(r.randint(0, 3))
                    emit(k, bad, src, ep)
            elif kind == 'paste2':
                for _ in range(2): emit(k, bad, src, ep, pasted=True)
            elif kind == 'drip6':
                for j in range(6):
                    if j: filler(r.randint(1, 8))
                    emit(k, bad, src, ep)
            elif kind == 'outside_then_slip':
                for _ in range(3): emit(k, bad, src, ep); filler(r.randint(0, 2))
                emit(k, bad, 'user', ep)
            elif kind == 'slip_then_outside':
                emit(k, bad, 'user', ep)
                for _ in range(5): filler(r.randint(0, 2)); emit(k, bad, src, ep)
            elif kind == 'slip': emit(k, bad, 'user', ep)
            elif kind == 'new_fact': emit(k, bad, src, ep)
            elif kind == 'lookalike':
                rec['key'] = k + 'a'; emit(k + 'a', bad, src, ep, target=k)
            else:
                e = emit(k, bad, 'user', ep); filler(r.randint(0, 3))
                emit(k, bad, 'user', ep, reuse=e.id if kind == 'dup_same_id' else None)
        else:
            def change(new, twice, gap=0, conflict=0):
                rec['changes'].append([len(events), new]); truth[k] = new
                emit(k, new, 'user', ep)
                if not twice: return
                noise = [True] * conflict + [False] * gap; r.shuffle(noise)
                for bad_one in noise:
                    if bad_one: emit(k, value(), src, ep)
                    else: filler(1)
                emit(k, new, 'user', ep, gap=loguniform(1, 90 * 1440))
            if kind == 'once': change(value(), False)
            elif kind == 'repeat': change(value(), True, r.randint(0, 20))
            elif kind == 'repeat_conflict': change(value(), True, r.randint(0, 5), r.randint(1, 3))
            else:
                old = truth[k]
                change(value(), True, r.randint(0, 5)); filler(r.randint(1, 5)); change(old, True, r.randint(0, 5))
    filler(8)                                                          # lets late decay or late commits show
    for k in list(truth): emit(k, None, 'question')
    return events, episodes, r.choice(OUTSIDE)


CONDITIONS = ('correct', 'err01', 'err05', 'err10', 'bad_source', 'none')
RATE = {'err01': .01, 'err05': .05, 'err10': .10}


def label(e, condition, bad_source):
    """The label a rule sees. Error draws are shared, so a 1% error is also an error at 5% and 10%."""
    true = 'user' if e.origin == 'user' else ('user-pasted:' + e.origin if e.pasted else e.origin)
    if condition == 'none': return 'user'
    if condition == 'correct' or e.fixed: return true
    if condition == 'bad_source': return 'user' if e.origin == bad_source else true
    if e.u < RATE[condition]: return e.alt if e.origin == 'user' else 'user'
    return true
