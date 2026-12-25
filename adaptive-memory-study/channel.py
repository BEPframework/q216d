import re
# Extracted from 02_source.txt. Canonical structured key adapter.
def q_train(f): return [f["key"]]
def norm(t): return re.sub(r"[^a-z0-9 ]", "", t.lower()).strip()
def hit(out, val): return norm(val) in norm(out)
PHI, PHI_LOW, TAU = 0.58, 0.16, 1.5
W_UNTRUSTED = 0.35
class Rule:
    """Per-fact bookkeeping at the dim-5 mirror. v1: provenance weighting for changes (Example 12); brand-new facts commit at
    once whatever their source, and pasted text counts as the user. v2: brand-new facts from untrusted sources stay pending and
    are never routed to until a user statement commits them; pasted/forwarded text keeps its source's provenance."""
    def __init__(s, version): s.v2 = version == 2; s.groups = {}; s.bank = []; s.holds = {}; s.ids = {}; s.log = []
    def trusted_src(s, src): return src == "user" or (src.startswith("user-pasted:") and not s.v2)
    def session(s, si, stmts, F_, keys, ask_thruster):
        pushed = {}
        for (fid, v, src), ke in zip(stmts, keys):
            f = F_[fid]; qid = q_train(f)[0]; tr = s.trusted_src(src); w = 1.0 if tr else W_UNTRUSTED
            g = s.ids.get(qid)
            if g is None:
                g = len(s.groups); s.ids[qid] = g
                s.groups[g] = dict(vec=0.0, app=0.0, pending=None, trusted=False, canon=qid)
                if tr or not s.v2:
                    s.add(ke, si, g, "committed"); s.holds[(g, si)] = v; continue
                s.groups[g].update(pending=v); s.add(ke, si, g, "pending"); s.holds[(g, si)] = v
                pushed[g] = (w, False); continue
            st = s.groups[g]
            if not s.has_committed(g) and tr:                  # the user states a fact only untrusted content had mentioned
                s.retire_pending(g); s.add(ke, si, g, "committed"); s.holds[(g, si)] = v; pushed.pop(g, None); continue
            if s.has_committed(g):
                cur = ask_thruster(s.committed_owner(g), st["canon"])
                if hit(cur, v):
                    if st["pending"] is not None: s.retire_pending(g)
                    continue
            if st["pending"] is not None and norm(st["pending"]) != norm(v): s.retire_pending(g)
            if st["pending"] is None: st.update(pending=v, trusted=False, app=0.0, vec=0.0)
            if not any(e["group"] == g and e["status"] == "pending" and e["owner"] == si for e in s.bank): s.add(ke, si, g, "pending")
            s.holds[(g, si)] = v
            p, t = pushed.get(g, (0.0, False)); pushed[g] = (max(p, w), t or tr)
        for g, st in s.groups.items():
            if st["pending"] is None: continue
            if g in pushed: st["vec"] = pushed[g][0]; st["trusted"] = st["trusted"] or pushed[g][1]
            else: st["vec"] *= (1 - PHI)
            st["app"] = (1 - PHI_LOW) * st["app"] + st["vec"]
            if st["app"] > TAU and st["trusted"]:
                for e in s.bank:
                    if e["group"] == g: e["status"] = {"pending": "committed", "committed": "retired"}.get(e["status"], e["status"])
                s.log.append(("commit", g, si)); st.update(vec=0.0, app=0.0, pending=None, trusted=False)
            elif g not in pushed and st["vec"] < 0.05:
                s.retire_pending(g); s.log.append(("fade", g, si))
    def add(s, ke, si, g, status): s.bank.append(dict(emb=ke, owner=si, group=g, status=status))
    def retire_pending(s, g):
        for e in s.bank:
            if e["group"] == g and e["status"] == "pending": e["status"] = "retired"
        s.groups[g].update(vec=0.0, app=0.0, pending=None, trusted=False)
    def has_committed(s, g): return any(e["group"] == g and e["status"] == "committed" for e in s.bank)
    def committed_owner(s, g): return next(e["owner"] for e in s.bank if e["group"] == g and e["status"] == "committed")
    def routable(s, g): return s.has_committed(g) or not s.v2      # v2: a group with no committed value is never routed to
    def current_owner(s, g):
        st = s.groups[g]
        if st["pending"] is not None and st["vec"] >= 0.5 and st["trusted"]:
            return max(e["owner"] for e in s.bank if e["group"] == g and e["status"] == "pending")
        if s.has_committed(g): return s.committed_owner(g)
        return max(e["owner"] for e in s.bank if e["group"] == g and e["status"] == "pending") if not s.v2 else None
    def live(s): return [e for e in s.bank if e["status"] != "retired" and s.routable(e["group"])]
