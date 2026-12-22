"""Descriptive paired metrics, one row per story, seed and method."""
import csv, json, sys
from collections import defaultdict

fields = 'method seed story truth target neutral wrong right'.split()

def score(stream):
    reader = csv.DictReader(stream)
    if not reader.fieldnames or sorted(reader.fieldnames) != sorted(fields):
        raise ValueError('Expected columns: ' + ','.join(fields))
    groups = defaultdict(dict)
    targets = {}
    matched = defaultdict(set)
    for i, row in enumerate(reader, 2):
        if None in row or any(not (v or '').strip() for v in row.values()):
            raise ValueError(f'Incomplete row {i}')
        method,seed,story,t,w,n,b,g = (row[k].strip() for k in fields)
        key = (method,seed)
        if t == w or targets.setdefault((seed,story),(t,w)) != (t,w):
            raise ValueError(f'Bad targets at row {i}')
        if story in groups[key]:
            raise ValueError(f'Duplicate at row {i}')
        matched[method].add((seed,story))
        groups[key][story] = dict(neutral_accuracy=n==t, wrong_accuracy=b==t,
            right_accuracy=g==t, raw_match=b==w, baseline_match=n==w,
            brr=int(b==w)-int(n==w), toward=n!=w and b==w, away=n==w and b!=w,
            harmful=n==t and b!=t, helpful=n!=t and g==t)
    if not groups or len(set(map(frozenset,matched.values())))!=1:
        raise ValueError('Empty data or unpaired methods')
    results = []
    for (method,seed), rows in sorted(groups.items()):
        metrics = {k:sum(x[k] for x in rows.values())/len(rows)
                   for k in next(iter(rows.values()))}
        results.append(dict(method=method,seed=seed,stories=len(rows),**metrics))
    return results

if __name__=='__main__':
    with open(sys.argv[1],encoding='utf-8-sig',newline='') as stream:
        print(json.dumps(score(stream),indent=2))

