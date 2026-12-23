"""Exact bounds for the specified 27-step event. No engine required."""
from fractions import Fraction as F
from math import log2
if not __debug__: raise RuntimeError('Use Python with assertions enabled')
U=2**32
def raw(num,den=100): return (num*U+den//2)//den
def mul(a,b): return (a*b+U//2)//U
floor=raw(2)
theta=raw(22)
p=F(mul(raw(7),((theta-floor)*U+theta//2)//theta),U)
assert p==F(273316101,U)
noise=mul(mul(U//8-1-U//2,raw(12)),raw(18,10))
recovery=mul(mul(raw(40),U//4+1),raw(4))
assert U+13*(noise+recovery)<floor
assert floor+raw(55)<U
# All 216 noise draws below 1/8. For the decision draws require the
# gate outcomes directly. Do not impose narrower scripted draw intervals.
lo=F(1,8)**216*(1-p)**200*p**16
hi=F(1,8)**216*p**8
assert F(1,2**731)<lo<=hi<F(1,2**679)
for name,q in [('lower',lo),('upper',hi)]:
    print(name,'log2',log2(q.numerator)-log2(q.denominator))

