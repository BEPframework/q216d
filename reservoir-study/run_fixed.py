"""Post-freeze bug fix for the reservoir study (added 2026-12-21, disclosed in the report).

The first sealed test run computed every job, then crashed while summarizing a descriptive baseline:
both Mackey-Glass horizons had locked the same AR order (p = 20), so the two AR baseline jobs shared one
result key and one overwrote the other (KeyError 'mg1|skip' in driver.secondary). No record was written
and no result was seen.

This wrapper leaves every frozen file byte-identical. It only:
  1. tags each AR baseline job's configuration with its task, so the two jobs get distinct keys
     (the AR model reads only "p" and is unchanged);
  2. after the jobs finish, merges the two tasks' AR results back under the key the frozen summary reads;
  3. saves the raw job results to disk before summarizing.
Settings, data, seeds, the lock, the summary code and every decision rule are unchanged.
"""
import json, os, pickle, sys
import driver as D

_orig_run_jobs = D.run_jobs


def run_jobs_fixed(specs, procs):
    tagged = []
    for s in specs:
        phase, secret, i, fam, arm, cfg, ridge, extras = s
        if arm == "ar" and ridge is not None and len(ridge) == 1:
            cfg = dict(cfg, task=next(iter(ridge)))
        tagged.append((phase, secret, i, fam, arm, cfg, ridge, extras))
    R = _orig_run_jobs(tagged, procs)
    for k in [k for k in R if k[2] == "ar" and "task" in json.loads(k[3])]:
        c = json.loads(k[3]); task = c.pop("task")
        base = (k[0], k[1], "ar", json.dumps(c, sort_keys=True))
        m = R.setdefault(base, {"scores": {}, "persistence": {}, "logs": {}, "cpu_s": 0.0})
        m["scores"].update(R[k]["scores"])
        m.setdefault("persistence", {}).update(R[k].get("persistence", {}))
        m["cpu_s"] += R[k]["cpu_s"]
    cp = os.environ.get("Q216D_CHECKPOINT")
    if cp:
        with open(cp, "wb") as f:
            pickle.dump(R, f)
    return R


D.run_jobs = run_jobs_fixed

if __name__ == "__main__":
    D.main()
