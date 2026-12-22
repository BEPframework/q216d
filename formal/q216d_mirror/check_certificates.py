"""Check the saved clock phases and projection gaps using Python integers only.
No engine required. Does not verify the universal proof or lane bounds.
"""
from math import gcd, isqrt
from pathlib import Path
import json
if not __debug__:
    raise RuntimeError("Enable assertions")

data = json.loads(Path(__file__).with_name("certificates.json").read_text())
U, G, M = 2**32, 2**60, 3622009729038561421
D, A = 68719477, 51539608
P = U*U*M
L = 2*U*pow(A,-1,M)%M
assert data["clock_multiple"] == P and data["L"] == L
res = sorted(i*L%M for i in range(64)) + [M]
gap = max(y-x for x,y in zip(res,res[1:]))
assert gap == data["largest_gap"] and 16*gap < M
freq = [((25+3*i)*U+12)//25 for i in range(12)]
assert freq == data["frequency"]
coefs = [(2**27*A*D*f)%M for f in freq]
assert coefs == data["coefficients"] and all(gcd(b,M)==1 for b in coefs)

def series(r, odd):
    assert 0 < 4*r < M
    term = r if odd else G
    total = term
    z = r*r//G
    for i in range(1,32):
        b = 2*i + int(odd)
        term = -(term*z//G)//(b*(b-1))
        total += term
        if not term:
            return total
    raise ArithmeticError("unexpected series length")

def radius(t,c,s):
    return isqrt(sum(((t*a+2**27)//G)**2 for a in (c,s)))

assert len(data["examples"]) == 10
for record in data["examples"]:
    m, n, j, h = (record[k] for k in ("target","N","j","h"))
    assert n == max(1000001,m+1) and j*L%M == h and M <= 32*h <= 3*M
    assert len(record["step_by_density"]) == 12
    for step, f in zip(record["step_by_density"],freq):
        assert 0 < step < P
        for tick in (step,step+P):
            ts = (tick*D*f+U//2)//U
            assert (((ts*A+U//2)//U)*2**28)%(2*M) == 2*j
            assert (2*ts*2**28)%(2*M) == 2*h
    assert series(2*h,False)>G//2 and series(2*h,True)>0
    c,s = series(2*j,False),series(2*j,True)
    assert all(70*G < 100*v < 72*G for v in (c,s))
    assert radius(6000000,c,s)>1000000 and radius(6*U,c,s)<7*U
    assert radius(n,c,s) == record["below"] < n-1
    assert radius(n+1,c,s) == record["above"] >= n
    if m == U:
        assert (c,s)==(815250227457927244,815227000543231362)
    print(m, "lower bound excludes target" if m<1000000 else "projection skips target")
print("PASS: 10 records, 12 densities, 2 clock occurrences each")

