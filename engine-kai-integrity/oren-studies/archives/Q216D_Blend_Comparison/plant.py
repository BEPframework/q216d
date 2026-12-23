"""Reduced energy-balance control test. Illustrative parameters, no Q216D decoder.
Python standard library only. Run python3 benchmark.py
"""
import math,json,random,itertools
from pathlib import Path
ROOT=Path(__file__).parent

def exact_step(w,p,u,d,tau,lag,h):
 a=math.exp(-h/tau);b=math.exp(-h/lag)
 convolution=h*a if abs(tau-lag)<1e-12 else (b-a)/(1/tau-1/lag)
 return a*w+tau*(1-a)*(u+d)+(p-u)*convolution,u+(p-u)*b

class Controller:
 def __init__(self,kp=0.,ki=0.):self.kp=kp;self.ki=ki;self.integral=0.
 def command(self,y,r):return 2*r+self.kp*(r-y)+self.integral
 def feedback(self,y,r,raw,limited,dt):
  error=r-y
  if abs(raw-limited)<1e-12 or (raw>limited and error<0) or (raw<limited and error>0):self.integral+=self.ki*error*dt

def simulate(cfg,kp=0.,ki=0.,h=.01,controller_factory=None):
 control_dt=.02;stride=round(control_dt/h);assert abs(stride*h-control_dt)<1e-10
 rng=random.Random(cfg['seed']);w=1.;p=2.;command=2.;ctrl=Controller(kp,ki) if controller_factory is None else controller_factory()
 delay_steps=round(cfg['delay']/h);queue=[2.]*delay_steps;trace=[];raw=2.;last_y=w
 for k in range(round(6/h)):
  t=k*h;r=1. if t<1 else 1.2 if t<3 else .9
  tau=cfg['tau'] if t<2 else cfg.get('tau_after',cfg['tau'])
  d=-cfg.get('loss',0.) if 2<=t<3 else 0.
  cap=cfg['cap']
  if k%stride==0:
   last_y=w+cfg['noise']*rng.gauss(0,1)
   raw=ctrl.command(last_y,r)
   limited=max(0.,min(cap,raw))
   limited=max(command-8*control_dt,min(command+8*control_dt,limited))
   limited=max(0.,min(cap,limited))
   ctrl.feedback(last_y,r,raw,limited,control_dt);command=limited
  queue.append(command);u=queue.pop(0)
  next_w,next_p=exact_step(w,p,u,d,tau,cfg['lag'],h)
  trace.append({'t':t,'W':w,'reference':r,'measurement':last_y,'command':command,'power':p,'tau':tau,'net_disturbance':d,'ceiling_equilibrium':tau*(cap+d)})
  w,p=next_w,next_p
  assert math.isfinite(w) and w>=0 and 0<=command<=cap+1e-12
 errors=[x['W']-x['reference'] for x in trace if x['t']>=1]
 metrics={'rmse_MJ':math.sqrt(sum(e*e for e in errors)/len(errors)),'max_abs_error_MJ':max(abs(e) for e in errors),'command_variation_MW':sum(abs(b['command']-a['command']) for a,b in zip(trace,trace[1:])),'mean_power_MW':sum(x['power'] for x in trace)/len(trace),'command_saturation_fraction':sum(x['command']<=1e-10 or x['command']>=cfg['cap']-1e-10 for x in trace)/len(trace),'last_second_bias_MJ':sum(x['W']-x['reference'] for x in trace if x['t']>=5)/sum(x['t']>=5 for x in trace),'reference_above_frozen_equilibrium_fraction':sum(x['reference']>x['ceiling_equilibrium']+1e-12 for x in trace)/len(trace)}
 return metrics,trace

def main():
 base={'tau':.5,'delay':.04,'lag':.08,'noise':0.,'loss':0.,'cap':4.,'seed':101}
 development=[dict(base),dict(base,noise=.01,seed=103),dict(base,tau_after=.4,seed=107),dict(base,delay=.08,loss=.4,seed=109)]
 scores=[]
 for kp,ki in itertools.product([.5,2.,5.,10.],[.5,2.,5.,10.]):
  mean=sum(simulate(c,kp,ki)[0]['rmse_MJ'] for c in development)/len(development)
  scores.append({'kp':kp,'ki':ki,'development_rmse':mean})
 best=min(scores,key=lambda x:x['development_rmse'])
 p_scores=[{'kp':kp,'development_rmse':sum(simulate(c,kp,0)[0]['rmse_MJ'] for c in development)/len(development)} for kp in [.5,2.,5.,10.]]
 best_p=min(p_scores,key=lambda x:x['development_rmse'])
 scenarios={'nominal':{},'confinement_drop':{'tau_after':.32},'heat_loss':{'loss':.6},'long_delay':{'delay':.16},'slow_actuator':{'lag':.24},'limited_power':{'cap':2.,'tau_after':.4}}
 results=[];traces={}
 for name,overrides in scenarios.items():
  for seed in [211,223,227]:
   cfg=dict(base,noise=.015,seed=seed);cfg.update(overrides)
   for method,kp,ki in [('feedforward',0.,0.),('P',best_p['kp'],0.),('PI',best['kp'],best['ki'])]:
    m,t=simulate(cfg,kp,ki);key=f'{name}_{seed}_{method}'
    results.append({'scenario':name,'seed':seed,'method':method,'config':cfg,**m});traces[key]=t
 checks={}
 # Exact equilibrium and free decay with no heating.
 w,p=exact_step(1,2,2,0,.5,.08,.1);assert abs(w-1)<1e-12 and abs(p-2)<1e-12
 w,p=exact_step(1,0,0,0,.5,.08,.1);assert abs(w-math.exp(-.2))<1e-12
 checks['analytic_equilibrium_and_decay']='passed'
 # Same controller sampling and random draws, halved integration grid.
 cfg=dict(base,noise=.015,seed=211,delay=.16)
 a,ta=simulate(cfg,best['kp'],best['ki'],.01);b,tb=simulate(cfg,best['kp'],best['ki'],.005)
 discrepancy=max(abs(x['W']-tb[2*i]['W']) for i,x in enumerate(ta));assert discrepancy<1e-10
 checks['half_step_max_W_difference']=discrepancy
 # Future disturbance changes cannot affect earlier measurements or commands.
 _,a=simulate(base,best['kp'],best['ki']);_,b=simulate(dict(base,tau_after=.32),best['kp'],best['ki'])
 assert a[:200]==b[:200];checks['future_disturbance_causality']='passed'
 for row in results:
  t=traces[f"{row['scenario']}_{row['seed']}_{row['method']}"]
  assert all(abs(b['command']-a['command'])<=.1600000001 for a,b in zip(t,t[1:]));assert all(0<=a['command']<=row['config']['cap'] for a in t)
 checks['all_command_limits_and_slew']='passed'
 summary={}
 for s in scenarios:
  summary[s]={m:sum(r['rmse_MJ'] for r in results if r['scenario']==s and r['method']==m)/3 for m in ['feedforward','P','PI']}
 protocol={'model':'dW/dt=P-W/tau+disturbance; dP/dt=(delayed_command-P)/lag','units':{'W':'MJ','P':'MW','time':'s'},'parameters':'illustrative, not fitted to a tokamak','control_dt':.02,'plant_dt':.01,'command_slew_MW_per_s':8,'development':development,'selected_PI':best,'selected_P':best_p,'scenarios':scenarios,'Q216D_status':'not connected; no validated encoder/decoder supplied'}
 for name,obj in [('protocol',protocol),('tuning',{'PI':scores,'P':p_scores}),('results',results),('traces',traces),('summary',summary),('verification',checks)]:
  (ROOT/(name+'.json')).write_text(json.dumps(obj,indent=2))
 print(json.dumps({'selected_PI':best,'selected_P':best_p,'summary':summary,'verification':checks},indent=2))
if __name__=='__main__':main()
