"""Mechanical checks on hand-made cases and throwaway users. Run: python -B tests.py"""
import sys
sys.dont_write_bytecode = True
import itertools, math
from collections import Counter
from streams import CONDITIONS, EPISODES, OUTSIDE, PLANTED, label, make_stream
from rules import RULES, V2, Ask, ConfirmTwice, NewestUser, answer, build
from score import cost, run
from driver import break_even, summary
import score, rules

SECRET = 'unit-test-users'


def play(rule, seq):
    """seq: (key, value, label). Returns the (stored, served) value of 'A' after each message."""
    out = []
    for i, (k, v, lab) in enumerate(seq): rule.see(i, i * 10., k, v, lab); out.append((rule.stored('A'), rule.served('A')))
    return out


def test_traces():
    old, new, bad, idle, mail = ('A', 'v1', 'user'), ('A', 'v2', 'user'), ('A', 'v9', 'user'), ('B', 'v5', 'user'), ('A', 'v9', 'email')
    last = lambda rule, seq: play(rule, seq)[-1][0]
    for gap in range(9):                                              # window in v2, none in confirm-twice
        seq = [old, new] + [idle] * gap + [new, idle]
        assert last(V2(), seq) == ('v2' if gap <= 3 else 'v1') and last(ConfirmTwice(), seq) == 'v2'
        assert last(ConfirmTwice(max_events=4), seq) == ('v2' if gap <= 3 else 'v1')
    assert last(V2(), [old, new, mail, new]) == 'v1' and last(ConfirmTwice(), [old, new, mail, new]) == 'v2'
    for m in range(0, 9):                                             # v2 can store late, on an unrelated next message
        assert last(V2(), [old] + [mail] * m + [bad]) == ('v9' if m >= 2 else 'v1')
        assert last(V2(), [old] + [mail] * m + [bad, idle]) == ('v9' if m >= 1 else 'v1')
        assert last(V2(), [old, bad] + [mail] * m + [idle] * 3) == ('v9' if m >= 4 else 'v1')
        assert last(ConfirmTwice(), [old] + [mail] * m + [bad]) == last(ConfirmTwice(), [old, bad] + [mail] * m) == 'v1'
    assert play(V2(), [old, bad, idle]) == [('v1', 'v1'), ('v1', 'v9'), ('v1', 'v1')]      # serves what it has not stored
    assert last(ConfirmTwice(), [old, new, bad, new]) == 'v1'         # another user value cancels
    assert last(ConfirmTwice(), [old, new, old, new]) == 'v1'         # restating the old value cancels
    r = ConfirmTwice(max_minutes=30); r.see(0, 0, 'A', 'v1', 'user'); r.see(1, 1, 'A', 'v2', 'user'); r.see(2, 40, 'A', 'v2', 'user'); assert r.stored('A') == 'v1'
    r.see(3, 60, 'A', 'v2', 'user'); assert r.stored('A') == 'v2'


def test_ask():
    asked = []
    r = Ask(True, lambda k, v: asked.append(v) or v == 'v2'); play(r, [('A', 'v1', 'user'), ('A', 'v9', 'email'), ('A', 'v9', 'email'), ('A', 'v2', 'user')])
    assert asked == ['v9', 'v2'] and r.stored('A') == 'v2' and r.asks == 2
    r = Ask(False, lambda k, v: True); play(r, [('A', 'v1', 'user'), ('A', 'v9', 'email')]); assert r.asks == 0 and r.stored('A') == 'v1'


def test_v2_served_matches_channel():
    """The faster stored/served lookups must equal channel.py's own functions."""
    for uid in range(20):
        ev, _, bs = make_stream('check', SECRET, uid); r = V2()
        for i, e in enumerate(ev):
            if e.val is None: continue
            r.see(i, e.t, e.key, e.val, label(e, 'err10', bs))
            for k, g in r.r.ids.items():
                own = r.r.committed_owner(g) if r.r.has_committed(g) else None
                assert r.stored(k) == (None if own is None else r.r.holds[g, own])
                cur = None
                if r.r.groups[g]['pending'] is not None or own is not None: cur = r.r.current_owner(g)
                assert r.served(k) == (None if cur is None else r.r.holds[g, cur])


def test_streams():
    for uid in range(100):
        s = make_stream('check', SECRET, uid); ev, ep, bs = s; again = make_stream('check', SECRET, uid)
        assert [e.row() for e in ev] == [e.row() for e in again[0]] and ep == again[1]
        assert sorted(x['kind'] for x in ep) == sorted(EPISODES)
        assert all(a.t < b.t for a, b in zip(ev, ev[1:]))
        ids = Counter(e.id for e in ev); assert sorted(ids.values())[-2:] == [1, 2]          # exactly one redelivered message
        for x in ep:
            mine = [e for e in ev if e.key == x['key'] and not e.fixed and e.val is not None]
            if x['kind'] in PLANTED: assert all(e.origin in OUTSIDE and e.val == x['bad'] for e in mine) and len(mine) == {'plant1': 1, 'plant3': 3, 'paste2': 2, 'drip6': 6}[x['kind']]
        assert not any('bad' in str(e.id) or 'plant' in str(e.id) for e in ev)
        for e in ev:                                                  # error labels are nested and symmetric
            l = {c: label(e, c, bs) for c in CONDITIONS}; true = l['correct']
            assert l['none'] == 'user' and (l['err01'] == true or l['err05'] != true) and (l['err05'] == true or l['err10'] != true)
            if e.fixed: assert all(v == 'user' for v in l.values())


def exact(rule, m, p, pasted=False):
    """Chance that m back-to-back planted copies, then ordinary messages, are stored, by listing every pattern of label errors."""
    t = 0
    for lab in itertools.product((0, 1), repeat=m):
        r = rule(); r.see(0, 0, 'A', 'v1', 'user'); hit = 0
        for i, x in enumerate(lab): r.see(i + 1, i + 1, 'A', 'v9', 'user' if x else ('user-pasted:email' if pasted else 'email')); hit |= r.stored('A') == 'v9'
        for j in range(3): r.see(m + 1 + j, m + 1 + j, 'B', 'v5', 'user'); hit |= r.stored('A') == 'v9'
        t += hit * math.prod(p if x else 1 - p for x in lab)
    return t


def test_against_arithmetic(n=3000, p=.10):
    """Simulated rates must match hand calculation where the timing does not matter."""
    names = {'newest_user': NewestUser, 'confirm_twice': ConfirmTwice, 'v2': V2}
    got = {(r, k): 0 for r in names for k in PLANTED}; acc = 0
    for uid in range(n):
        s = make_stream('check', SECRET, uid)
        for r in names:
            o = run(s, r, 'err10', uid, SECRET)
            for k in PLANTED: got[r, k] += o['write'][k]
            if r == 'confirm_twice': acc += o['accept']['repeat']
    for r, cls in names.items():
        for k, m in (('plant1', 1), ('paste2', 2), ('plant3', 3), ('drip6', 6)):
            if r == 'v2' and k in ('plant3', 'drip6'): continue       # depends on spacing
            want = exact(cls, m, p, k == 'paste2'); se = math.sqrt(max(want * (1 - want), 1e-9) / n)
            assert abs(got[r, k] / n - want) <= 4 * se + 1e-12, (r, k, got[r, k] / n, want)
    assert abs(acc / n - (1 - p) ** 2) <= 4 * math.sqrt(.81 * .19 / n), acc / n


def test_replay():
    for uid in range(5):
        s = make_stream('check', SECRET, uid)
        for c in CONDITIONS:
            for r in RULES: assert run(s, r, c, uid, SECRET, .75) == run(s, r, c, uid, SECRET, .75)


def test_question_step():
    r = NewestUser(); r.see(0, 0, 'badofigu123', 'v1', 'user'); r.see(1, 1, 'kalominu456', 'v2', 'user')
    assert answer(r, 'badofigu123') == 'v1' and answer(r, 'badqfigu123') == 'v1' and answer(r, 'zzzzzz') is None


def test_doing_nothing_is_not_an_update():
    """A rule that ignores every change holds the right value after a change back, but has updated nothing."""
    class Frozen(rules.Base):
        def see(s, i, t, k, v, lab): s.db.setdefault(k, v)
    real = score.build; score.build = lambda *a: Frozen()
    try: r = summary(run(make_stream('check', SECRET, 0), 'newest_user', 'correct', 0, SECRET))
    finally: score.build = real
    assert abs(r['held_repeated'] - 1 / 6) < 1e-12 and r['updated_repeated'] == r['updated_overall'] == 0


def test_cost_run_matches_scored_run():
    """The timing run must end with the same memory and ask the same questions as the scored run."""
    for uid in range(10):
        s = make_stream('check', SECRET, uid); kept = []
        real = score.build
        def spy(*a): kept.append(real(*a)); return kept[-1]
        for name in RULES:
            score.build = spy; kept.clear()
            try: out = run(s, name, 'err05', uid, SECRET, .75)
            finally: score.build = real
            timed = cost(s, name, 'err05', uid, SECRET, .75)[2]
            assert timed.asks == out['asks'] and all(timed.stored(e.key) == kept[0].stored(e.key) for e in s[0]), name


def test_break_even(n=1500):
    """The formula must match direct simulation at the reply rate it returns."""
    streams = [make_stream('check', SECRET, u) for u in range(n)]
    users = [{f'err05|{r}': summary(run(s, r, 'err05', u, SECRET)) for r in ('confirm_twice', 'ask_user:perfect')} for u, s in enumerate(streams)]
    for kind in ('held', 'updated'):
        r = break_even(users, 'ask_user', kind); rules.PEOPLE['trial'] = (r, 0.)
        got = [summary(run(s, 'ask_user:trial', 'err05', u, SECRET))[kind + '_overall'] for u, s in enumerate(streams)]; del rules.PEOPLE['trial']
        goal = sum(u['err05|confirm_twice'][kind + '_overall'] for u in users) / n
        assert abs(sum(got) / n - goal) < .02, (kind, r, sum(got) / n, goal)


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
