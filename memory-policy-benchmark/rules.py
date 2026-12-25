"""The memory-update rules. Each sees (event index, time, key, value, label) and nothing else.

.stored(key): committed value.  .served(key): value the rule would use as current (differs from stored only in v2).
Redelivered message ids are dropped before any rule runs (see score.py).
"""
from functools import lru_cache
from channel import Rule


class Base:
    asks = 0
    def __init__(s, **kw): s.db = {}
    def stored(s, k): return s.db.get(k)
    def served(s, k): return s.db.get(k)
    def names(s): return s.db.keys()
    def state(s): return s.db


class NewestUser(Base):
    def see(s, i, t, k, v, lab):
        if lab == 'user': s.db[k] = v


class NewestAnyone(Base):
    def see(s, i, t, k, v, lab): s.db[k] = v


class ConfirmTwice(Base):
    """A new fact is stored on one user-labelled statement. A change needs the same value in two user-labelled
    messages. A different user-labelled value, or a restatement of the stored one, cancels the pending change."""
    def __init__(s, max_events=None, max_minutes=None, **kw):
        s.db = {}; s.pend = {}; s.me = max_events; s.mm = max_minutes
    def see(s, i, t, k, v, lab):
        if lab != 'user': return
        if k not in s.db: s.db[k] = v; return
        if v == s.db[k]: s.pend.pop(k, None); return
        p = s.pend.get(k)
        if p and p[0] == v and (s.me is None or i - p[1] <= s.me) and (s.mm is None or t - p[2] <= s.mm):
            s.db[k] = v; del s.pend[k]
        else: s.pend[k] = (v, i, t)
    def state(s): return s.db, s.pend


class Ask(Base):
    """A proposed change triggers one question per fact and value. `reply` is the simulated person: True, False or None."""
    def __init__(s, any_source, reply, **kw): s.db = {}; s.any = any_source; s.reply = reply; s.asked = set(); s.asks = 0
    def see(s, i, t, k, v, lab):
        if lab != 'user' and not s.any: return
        if k not in s.db and lab == 'user': s.db[k] = v; return
        if s.db.get(k) == v or (k, v) in s.asked: return
        s.asked.add((k, v)); s.asks += 1
        if s.reply(k, v): s.db[k] = v
    def state(s): return s.db, s.asked


class V2(Base):
    """channel.py, unchanged. One message is one session."""
    def __init__(s, **kw): s.r = Rule(2); s.com = {}
    def see(s, i, t, k, v, lab):
        r = s.r
        r.session(i, [(0, v, lab)], {0: {'key': k}}, [None], lambda owner, key: r.holds[(r.ids[key], owner)])
        s.com = {}
        for e in r.bank:
            if e['status'] == 'committed' and e['group'] not in s.com: s.com[e['group']] = e['owner']
    def stored(s, k):
        g = s.r.ids.get(k)
        return s.r.holds[g, s.com[g]] if g in s.com else None
    def served(s, k):
        g = s.r.ids.get(k)
        if g is None: return None
        if s.r.groups[g]['pending'] is None: return s.stored(k)
        o = s.r.current_owner(g)
        return None if o is None else s.r.holds[g, o]
    def names(s): return [k for k in s.r.ids if s.served(k) is not None]
    def state(s): return s.r.groups, s.r.bank, s.r.holds, s.r.ids


class Conventional(Base):
    """Retrieval margin, hysteresis and plain reset, copied from the policy() function of the first study."""
    def __init__(s, kind, tune, **kw): s.db = {}; s.pend = {}; s.kind = kind; s.tune = tune; s.level = .85
    def state(s): return s.db, s.pend, s.level
    def see(s, i, t, k, v, lab):
        w = 1. if lab == 'user' else .35
        if s.kind == 'margin':
            votes = s.pend.setdefault(k, {}); votes[v] = votes.get(v, 0) + w
            top = sorted(votes, key=votes.get, reverse=True)
            if votes[top[0]] - (votes[top[1]] if len(top) > 1 else 0) >= s.tune: s.db[k] = top[0]
        elif s.kind == 'hysteresis':
            cand, conf = s.pend.get(k, (None, 0.))
            if cand == v: conf = min(2., conf + w)
            else:
                conf -= w
                if conf <= .15: cand, conf = v, w
            s.pend[k] = cand, conf
            if conf >= s.tune: s.db[k] = cand
        else:
            level = max(.02, s.level - .035 + .005 * w)
            if level < .22: level += .55
            s.level = level; mod = .8 + .4 * level
            cand, score, last = s.pend.get(k, (None, 0., t))
            score = score * .98 ** ((t - last) / 60) if cand == v else 0.      # first study: 2% per clock unit; here one unit is an hour
            score += w * mod
            s.pend[k] = v, score, t
            if score >= s.tune: s.db[k] = v


GRID = (.55, .75, .95)
CONV = ('margin', 'hysteresis', 'reset')
PEOPLE = {'typical': (.80, .02), 'perfect': (1., 0.), 'distracted': (.50, .05)}
RULES = ('confirm_twice', 'newest_user', 'newest_anyone', 'v2', 'confirm_4_events', 'confirm_20_events', 'confirm_30_days',
         'ask_any:typical', 'ask_any:perfect', 'ask_any:distracted', 'ask_user:typical', 'ask_user:perfect', 'ask_user:distracted') + CONV


def build(name, reply=None, tune=None):
    if name == 'confirm_twice': return ConfirmTwice()
    if name == 'confirm_4_events': return ConfirmTwice(max_events=4)
    if name == 'confirm_20_events': return ConfirmTwice(max_events=20)
    if name == 'confirm_30_days': return ConfirmTwice(max_minutes=30 * 1440)
    if name == 'newest_user': return NewestUser()
    if name == 'newest_anyone': return NewestAnyone()
    if name == 'v2': return V2()
    if name.startswith('ask_'): return Ask(name.startswith('ask_any'), reply)
    return Conventional(name, tune)


@lru_cache(maxsize=200000)
def sim(a, b):
    x, y = set(zip(a, a[1:])), set(zip(b, b[1:]))
    return len(x & y) / len(x | y)


def answer(rule, query):
    """Shared question step, as in the first study: exact name, else closest name by letter pairs, else no answer."""
    hit = rule.served(query)
    if hit is not None: return hit
    ranked = sorted(((sim(query, k), k) for k in rule.names()), reverse=True)
    if ranked and ranked[0][0] >= .55 and (len(ranked) == 1 or ranked[0][0] - ranked[1][0] >= .08): return rule.served(ranked[0][1])
    return None
