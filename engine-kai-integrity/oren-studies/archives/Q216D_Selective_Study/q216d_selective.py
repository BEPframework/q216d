"""Adapted from the supplied selective checker. Default v3 only."""
import math
from decimal import Decimal
U=1<<32
def q(s):return int((Decimal(s)*U).to_integral_value())
def mul(a,b):return (a*b+U//2)//U
DT_SPEED=q('0.016')
FREQ=[q(Decimal(1)+i*Decimal('0.12')) for i in range(12)]
ALPHA=q('0.15')
TWO_PI_Q=q('6.2831853071795864769252867665590057683943387987502')
PERIOD5=(TWO_PI_Q*U+ALPHA//2)//ALPHA
CHEAP={2,3,4,5,7}
def clock_ts(n_prev,t0,k):return mul(t0+(n_prev+1)*DT_SPEED,FREQ[k])
def expected_signal(r,ts,aligned=False):
    x=ts/U
    if r in (2,3):return math.cos(2*x)
    if r==4:return math.sin(2*x)
    if r==5:return math.exp(-(ALPHA/U)*((ts%PERIOD5)/U)*0.05)*math.cos(2*x)
    if r==7:
        a=mul(2*ts,ALPHA)/U if aligned else 2*x*0.15
        return 0.5+0.25*math.sin(a)
    raise ValueError(r)
def expected_drain(r,ts,aligned=False):
    return min(abs(expected_signal(r,ts,aligned))*0.035,0.055)*U
def lane_ok(r,ts,lower,upper,tol=16,aligned=False):
    return r not in CHEAP or lower-tol<=expected_drain(r,ts,aligned)<=upper+tol
