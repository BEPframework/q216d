"""Equivalent in-memory sequence and window logic from the pasted v3r, exercised on local v3."""
import os,json
from pathlib import Path
import q216d_kai3 as K
def digest(n,m):return K.sha3(b'KAI3R-seq'+n.to_bytes(8,'big')+K.sha3(m))
log=K.CertLog()
p=K.Pair('alice',K.Device('void','alice',None,debug=True),K.LocalLink(K.Device('vector','alice',None,debug=True),os.urandom(32)),8,log)
rec=K.recovery_pub(os.urandom(32))
log.register('alice',p.identity_pub,rec)
def sign(n):
    m=os.urandom(12);h=digest(n,m)
    return n,m,K.Sig3(p.A.epoch,p.A.root(),len(p.A.leaves),p.A.sign_msg(h),p.link.call('sign_msg',h))
class V(K.Verifier3):
    def __init__(self,fresh=False):
        super().__init__('alice',p.identity_pub,rec,fresh,log.pub)
        self.top=self.seen=0
        self.sync(log)
    def check(self,q,m,s):
        if q<1 or s.epoch not in self.pubs or (self.fresh_only and s.epoch!=self.latest):return False
        if self.revoked_from is not None and s.epoch>=self.revoked_from:return False
        a,b=self.pubs[s.epoch];body=s.body(self.identity,digest(q,m))
        if not (K._verify2(a,s.sigsA,body) and K._verify2(b,s.sigsB,body)):return False
        if q>self.top:
            self.seen=((self.seen<<(q-self.top))|1)&((1<<64)-1)
            self.top=q
            return True
        off=self.top-q
        if off>=64 or (self.seen>>off)&1:return False
        self.seen|=1<<off
        return True
v=V();first=sign(1);held=sign(2);new=sign(3)
out={'first':v.check(*first),'repeat':v.check(*first),'new_verifier_same_epoch':V().check(*first)}
p.next_epoch();v.sync(log)
out.update(repeat_after_rotation=v.check(*first),unseen_old_default=v.check(*held),unseen_old_strict=V(True).check(*held),restart_old_default=V().check(*first),current=v.check(*sign(4)))
print(out)
Path('replay.json').write_text(json.dumps(out,indent=2))
