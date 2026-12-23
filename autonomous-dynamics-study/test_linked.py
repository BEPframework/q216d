"""C port against the unmodified engine's dimensions (native stream), bit for bit, free-running and with ring links plus a pulse."""
import numpy as np, q216d_fixed as Q
from adapter import DrivenThruster
from linked import *
T=1500; ok=True
for off in ("0","137.25"):
    tab,rot=tables(off,T)
    for seed,g,sw,rest in ((216,0,1,1),(7,40,1,1),(8,100,0,1),(9,40,1,0),(10,160,1,1)):
        S,M=sim(tab,rot,graph("ring" if g else "none"),g,seed,sw=sw,rest=rest,matched=0,k0=3,t0=500,t1=600,b=8)
        t=DrivenThruster(seed,phase_offset=off,switching=bool(sw),restoration=bool(rest)); bad=0
        for n in range(T):
            s=[d.dims[4].stab for d in t.densities]; B=[]
            for k in range(12):
                x=g*(s[(k+1)%12]+s[(k-1)%12]-2*s[k]); x=-(-x//2) if x<0 else x//2
                if k==3 and 500<=n<600: x+=8*Q.ONE
                B+=[x]*8
            t.step(B)
            bad+=any(Q.to_float(d.mag)!=M[n,k] or Q.to_float(d.dims[4].stab)!=S[n,k] for k,d in enumerate(t.densities))
        print(off,seed,"g",g,"switch",sw,"restore",rest,"steps that differ:",bad); ok&=bad==0
print("ALL IDENTICAL" if ok else "MISMATCH")
