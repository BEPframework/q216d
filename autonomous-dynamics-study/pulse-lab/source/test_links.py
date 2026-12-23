import sys,copy,json,hashlib,random,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,sys.argv[1])
import q216d_fixed as Q
from adapter import DrivenThruster
from reservoirs import CommonDraw,_step_common
modes=['Isolated','Ring','Observer','Mirror','Shuffled']
def pair(seed):
 r=random.Random(seed)
 while True:
  a=list(range(12));r.shuffle(a);p=[0]*12
  for i,j in zip(a[::2],a[1::2]):p[i]=j;p[j]=i
  if p[0] not in (1,11) and sum((i-p[i])%12 in (1,11) for i in range(12))==4:return p
def run(args):
 seed,mode,native=args
 p=pair(seed) if mode==4 else list(reversed(range(12)))
 cd=CommonDraw('link'+str(seed))
 def step(t,pulse):
  s=[d.dims[4].stab for d in t.densities]
  o=[d.dims[4].obs for d in t.densities]
  b=[]
  for i in range(12):
   nb=[(i-1)%12,(i+1)%12]+([p[i]] if mode>=3 else [])
   v=sum((s[j]-s[i])*(1 if mode!=2 or o[i]==o[j] else .25) for j in nb)
   x=round(40*v/len(nb)) if mode else 0
   b.extend([x+(12*Q.ONE if pulse and i==0 else 0)]*8)
  if native:t.step(b)
  else:_step_common(t,b,cd)
  return [[d.dims[4].stab,d.mag] for d in t.densities]
 t=DrivenThruster(seed)
 for i in range(160):step(t,False)
 u=copy.deepcopy(t);frames=[]
 for n in range(300):
  a=step(t,30<=n<50);b=step(u,False)
  if n<30:assert a==b
  if not mode and not native:assert a[1:]==b[1:]
  frames.append([[round(v/Q.ONE,6) for v in x+y] for x,y in zip(a,b)])
 return dict(seed=seed,mode=mode,native=native,p=p,frames=frames)
if __name__=='__main__':
 with ProcessPoolExecutor(4) as ex:
  data=list(ex.map(run,[(s,m,n) for n in range(2) for s in range(216,220) for m in range(5)]))
 Path('traces.json').write_text(json.dumps(data,separators=(',',':')))
 print(len(data),hashlib.sha256(Path(Q.__file__).read_bytes()).hexdigest())
