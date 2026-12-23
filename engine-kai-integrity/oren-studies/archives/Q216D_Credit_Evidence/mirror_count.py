"""Structural count. Run with Python 3. No engine or external packages needed."""
from itertools import product
from collections import Counter
import json
def labels(bits):
    js=(1,2,3,4,6,7,8,9)
    return tuple(10-j if b else j for j,b in zip(js,bits))
def canonical(x):return 3 if x==2 else x
def enumerate_maps():
    counts=Counter(); signatures=set(); tagged=set()
    for bits in product((0,1), repeat=8):
        r=labels(bits)
        tagged.add(r)
        sig=tuple(sorted(map(canonical,r)))
        signatures.add(sig)
        dup=sum(bits[k]!=bits[-1-k] for k in range(4))
        assert len(set(r))==8-dup
        alias=int(2 in r and 3 in r)
        assert len(set(sig))+1==9-dup-alias
        counts[len(set(sig))+1]+=1
    assert len(signatures)==81 and len(tagged)==256
    return dict(labeled_patterns=len(tagged),unordered_signal_multisets=len(signatures),
                distinct_signal_calls_including_R5=dict(sorted(counts.items())),
                mean_if_uniform=sum(k*v for k,v in counts.items())/256,
                twelve_density_pattern_tuples=81**12)
if __name__=='__main__':print(json.dumps(enumerate_maps(),indent=2))

