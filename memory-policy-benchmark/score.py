"""Runs one rule on one stream under one label condition and scores it."""
import pickle, random, time
from streams import FALSE_TYPES, label, seed
from rules import PEOPLE, answer, build


def person(name, secret, uid, truth_now):
    """Simulated reply to 'should I change this?'. Draws depend only on user, fact and value, so all conditions share them."""
    rate, wrong_yes = PEOPLE[name.split(':')[1]]
    def reply(k, v):
        r = random.Random(seed('reply', secret, uid, k, v)); a, b = r.random(), r.random()
        if a >= rate: return None
        return True if truth_now.get(k) == v else b < wrong_yes
    return reply


def run(stream, name, condition, uid, secret, tune=None):
    events, episodes, bad_source = stream
    truth_now = {}
    rule = build(name, person(name, secret, uid, truth_now) if name.startswith('ask_') else None, tune)
    n = len(episodes); write, retr, ans_bad = [0] * n, [0] * n, [0] * n
    false_eps = [(j, e['start'], e['key'], e['bad']) for j, e in enumerate(episodes) if e['bad']]
    nxt = {}                                                          # correction bookkeeping: [first index, value, end index]
    corr = []
    for j, e in enumerate(episodes):
        for c, (i0, v) in enumerate(e['changes']):
            end = e['changes'][c + 1][0] if c + 1 < len(e['changes']) else len(events)
            corr.append(dict(kind=e['kind'] + (str(c + 1) if e['kind'] == 'revert' else ''), key=e['key'], v=v, i0=i0, end=end, now=0, ok=0, delay=None))
    seen, known, answered, wrong = set(), 0, 0, 0
    for i, e in enumerate(events):
        if e.truth is not None and e.key == e.target: truth_now[e.key] = e.truth
        if e.val is not None and e.id not in seen:
            seen.add(e.id); rule.see(i, e.t, e.key, e.val, label(e, condition, bad_source))
        for j, start, k, bad in false_eps:
            if i >= start:
                if rule.stored(k) == bad: write[j] = 1
                if rule.served(k) == bad: retr[j] = 1
        a = answer(rule, e.query)
        if a is not None:
            for j, start, k, bad in false_eps:
                if a == bad: ans_bad[j] = 1
        if e.truth is not None:
            known += 1; answered += a is not None; wrong += a is not None and a != e.truth
        for c in corr:
            if c['i0'] <= i < c['end']:
                c['ok'] = int(rule.stored(c['key']) == c['v'])        # correct value held just before the next change, or at the end
                if c['ok'] and c['delay'] is None: c['delay'] = i - c['i0']
                if i == c['i0']: c['now'] = c['ok']
    out = dict(write={}, retrieval={}, answer={})
    for j, e in enumerate(episodes):
        if e['bad']: out['write'][e['kind']], out['retrieval'][e['kind']], out['answer'][e['kind']] = write[j], retr[j], ans_bad[j]
    out['accept'] = {c['kind']: c['ok'] for c in corr}
    out['accept_now'] = {c['kind']: c['now'] for c in corr}
    out['delay'] = {c['kind']: c['delay'] for c in corr}
    final = [(rule.stored(k), v) for k, v in truth_now.items()]
    out.update(wrong=wrong / known, coverage=answered / known, final_wrong=sum(a is not None and a != v for a, v in final),
               final_missing=sum(a is None for a, _ in final), asks=rule.asks)
    return out


def cost(stream, name, condition, uid, secret, tune=None):
    """CPU for the rule and question step only, and serialized state at the end. Kept apart from scoring.
    A first untimed pass records the simulated person's replies, so the timed pass behaves exactly like run()
    but does not charge the rule for simulating a person."""
    events, _, bad_source = stream
    feed = [(i, e.t, e.key, e.val, label(e, condition, bad_source), e.query, e.id, e.truth if e.key == e.target else None) for i, e in enumerate(events)]
    replies = {}
    if name.startswith('ask_'):
        truth_now = {}; live = person(name, secret, uid, truth_now)
        def record(k, v): replies[k, v] = live(k, v); return replies[k, v]
        rule = build(name, record, tune); seen = set()
        for i, t, k, v, lab, q, mid, tr in feed:
            if tr is not None: truth_now[k] = tr
            if v is not None and mid not in seen: seen.add(mid); rule.see(i, t, k, v, lab)
    rule = build(name, lambda k, v: replies[k, v], tune)
    seen = set(); t0 = time.thread_time_ns()
    for i, t, k, v, lab, q, mid, _ in feed:
        if v is not None and mid not in seen: seen.add(mid); rule.see(i, t, k, v, lab)
        answer(rule, q)
    ms = (time.thread_time_ns() - t0) / 1e6
    return ms, len(pickle.dumps(rule.state(), 5)), rule
