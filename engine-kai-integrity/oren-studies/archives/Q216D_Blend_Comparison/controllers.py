"""New paired measurement-filter/controller adapter. Not original Q216D engine.
Sensor samples -> filter bank -> pair selection -> error -> PI -> shared limiter.
No plant state, disturbance or future values enter this class.
"""
import math
import numpy as np

class Feedback:
 def __init__(self,kp,ki):self.kp=kp;self.ki=ki;self.integral=0.;self.error=0.
 def estimate(self,y):return y
 def command(self,y,r):
  self.error=r-self.estimate(y)
  return 2*r+self.kp*self.error+self.integral
 def feedback(self,y,r,raw,limited,dt):
  error=self.error
  if abs(raw-limited)<1e-12 or raw>limited and error<0 or raw<limited and error>0:self.integral+=self.ki*error*dt

class EMA(Feedback):
 def __init__(self,kp,ki,tau):super().__init__(kp,ki);self.alpha=1 if tau==0 else 1-math.exp(-.02/tau);self.state=None
 def estimate(self,y):
  if self.state is None:self.state=y
  else:self.state+=self.alpha*(y-self.state)
  return self.state

class Paired(Feedback):
 def __init__(self,kp,ki,scale,blend,switching=True,layers=12):
  super().__init__(kp,ki);self.blend=blend;self.switching=switching
  widths=np.array([0,.01,.02,.04,.08,.16,.32,.64,1.28])[None,:]*(1+.12*np.arange(layers))[:,None]*scale
  self.alpha=np.ones_like(widths);nonzero=widths>0;self.alpha[nonzero]=1-np.exp(-.02/widths[nonzero])
  self.bank=None;self.risk=np.full_like(widths,.015**2);self.selected=np.broadcast_to(np.arange(9),widths.shape).copy();self.flips=0
 def estimate(self,y):
  if self.bank is None:self.bank=np.full_like(self.alpha,y)
  else:
   self.risk+=(1-math.exp(-.02/.25))*((self.bank-y)**2-self.risk)
   self.bank+=self.alpha*(y-self.bank)
  if self.switching:
   other=np.where(self.selected==np.arange(9),np.arange(8,-1,-1),np.arange(9))
   change=np.take_along_axis(self.risk,other,1)<.98*np.take_along_axis(self.risk,self.selected,1)
   self.flips+=int(change.sum());self.selected=np.where(change,other,self.selected)
  estimate=float(np.take_along_axis(self.bank,self.selected,1).mean())
  return (1-self.blend)*y+self.blend*estimate
