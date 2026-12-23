import time, numpy as np; from linked import *
z=np.load("tables.npz"); tab,rot=z["t0"],z["r0"]; G=graph("ring")
def t(**k):
    a=time.perf_counter(); [sim(tab,rot,G,40,i,**k) for i in range(200)]; return (time.perf_counter()-a)/200/len(tab)*1e6
print("C us/step (signals precomputed): Q216D",round(t(),2),"reset",round(t(sys=1,drain=.0167),2),"linear",round(t(sys=2,lin=[.35,.06,.05]),2))
