"""Default engine v3 only. Standalone inverse transition checker and paired study."""
import copy, random, statistics, time, json, collections, hashlib
from pathlib import Path
import q216d_fixed as Q
import q216d_selective as S
tols=json.loads(Path(__file__).with_name('calibration.json').read_text())['frozen']
U=2**32
def fix(n,d=100):return (n*U+d//2)//d
def mul(a,b):return (a*b+U//2)//U
T,LO,REST=map(fix,[22,2,55])
CAP=fix(55,1000)
def stream(start):
    # Index directly from a trusted pre-step counter, separate from the engine object.
    i=0
    while True:
        i+=1
        z=(start+i*11400714819323198485)%2**64
        z=((z^(z//2**30))*13787848793156543929)%2**64
        z=((z^(z//2**27))*10723151780598845931)%2**64
        yield (z^(z//2**31))//U
def snap(t):
    return tuple(tuple((d.trit(),d.stab) for d in row.dims) for row in t.densities)
idx=(0,1,2,3,5,6,7,8)
def check(old,new,seed,mode,n=0,t0=0):
    selective=mode in ("original","aligned","original16")
    if selective:
        tol=16 if mode=="original16" else tols[mode]
        aligned=mode=="aligned"
        mode="circle"
    draws=stream(seed)
    for k,(a,b) in enumerate(zip(old,new)):
        if selective:ts=S.clock_ts(n,t0,k)
        pressures=[0,0]
        intervals={}
        for j in idx:
            pole,s=a[j];p,v=b[j]
            pressures[pole]+=(s-T)//8
            noise=mul(mul(next(draws)-U//2,fix(12)),fix(18,10))
            base=s+noise+mul(mul(fix(40),s-mul(s,s)),fix(4))
            raw=v-REST if p!=pole else v
            if not LO<=raw<=U:return False
            if raw<T:
                threshold=mul(fix(7),((T-raw)*U+T//2)//T)
                if (next(draws)<threshold)!=(p!=pole):return False
            elif p!=pole:return False
            # Infer an interval for the unobserved drain, including both clamp boundaries.
            lower=0 if raw==U else max(0,base-raw)
            upper=CAP if raw==LO else min(CAP,base-raw)
            if lower>upper:return False
            if mode=='base':continue
            if mode=='mirror':
                key=min(j,8-j)
                if j>4 and a[8-j][0]==pole:continue
            else:
                key=8-j if pole else j
                if mode in ('alias','bound','circle') and key==2:key=1
            if key in intervals:
                l,h=intervals[key];lower=max(l,lower);upper=min(h,upper)
                if lower>upper:return False
            intervals[key]=(lower,upper)
        if mode in ('bound','circle'):
            radius=fix(35,1000)
            for key in (1,3):
                if key in intervals and intervals[key][0]>radius+1:return False
            if mode=='circle' and 1 in intervals and 3 in intervals:
                l,h=intervals[1];m,upper_sine=intervals[3]
                if l*l+m*m>(radius+2)**2 or h*h+upper_sine*upper_sine<(radius-2)**2:return False
        if selective:
            # Merged R2/R3 use the same drain. Index 4 is the observer, never a drain.
            for key in (1,3,6):
                if key in intervals and not S.lane_ok(key+1,ts,*intervals[key],tol,aligned):return False
        x,y=pressures
        obs=a[4][0]
        if x>fix(20)>y:obs=0
        elif y>fix(20)>x:obs=1
        elif max(x,y)<fix(7):obs=2
        if b[4]!=(obs,(sum(b[j][1] for j in idx)+4)//8):return False
    return True
def perturb(t,lanes):
    for k,j in lanes:
        d=t.densities[k].dims[j]
        def changed(ts,d=d):
            Q.Dimension.compute(d,ts)
            d.sig+=fix(1,1000)
            return d.sig
        d.compute=changed
def main():
    rng=random.Random(73139)
    stats=collections.defaultdict(collections.Counter)
    timings=collections.defaultdict(list)
    modes=['circle','original','aligned','original16']
    extra=random.Random(8866)
    available=0
    def trial(label,out,seed,expected):
        r=stats[label];r['attempts']+=1
        if out==clean and label!='clean':return
        r['eligible']+=1
        flags={}
        order=modes[step%4:]+modes[:step%4]
        for mode in order:
            start=time.perf_counter_ns()
            flags[mode]=not check(prev,out,seed,mode,n,t0)
            if label=='clean':timings[mode].append(time.perf_counter_ns()-start)
            r[mode]+=flags[mode]

        assert not flags['circle'] or all(flags.values())
        r['repeat']+=out!=expected
    for s in range(8):
        t=Q.Thruster(1900+s)
        for step in range(150):
            prev=snap(t);startseed=t.rng.s;n=t.n;t0=t.t0
            # Independent deep copies only for creating paired inputs. Excluded from timed update.
            rep,noise,wrong,small=[copy.deepcopy(t) for _ in range(4)]
            for row in noise.densities:
                for dim in row.dims:dim.sigma=0
            wrong.rng.s^=rng.getrandbits(64);badseed=wrong.rng.s
            shared=copy.deepcopy(wrong)
            shared.update()
            lane=(rng.randrange(12),rng.choice(idx))
            perturb(small,[lane])
            matches=[(k,j) for k,a in enumerate(prev) for j in range(4) if a[j][0]!=a[8-j][0]]
            if matches:
                k,j=rng.choice(matches)
                single,both=copy.deepcopy(t),copy.deepcopy(t)
                perturb(single,[(k,j)]);perturb(both,[(k,j),(k,8-j)])
                single.update();both.update()
            choices=[]
            for k,a0 in enumerate(prev):
                cos=[(k,j) for j in idx if (8-j if a0[j][0] else j) in (1,2)]
                sin=[(k,j) for j in idx if (8-j if a0[j][0] else j)==3]
                if cos and sin:choices.append((cos,sin))
            available+=len(choices)
            if choices:
                cos,sin=extra.choice(choices)
                bias,phase=copy.deepcopy(t),copy.deepcopy(t)
                perturb(bias,cos)
                for k,j in cos+sin:phase.densities[k].dims[j].params.phi+=fix(1,1000)
                bias.update();phase.update()
            t.update();clean=snap(t)
            if choices:
                trial('cosine_bias',snap(bias),startseed,clean)
                trial('phase_shift',snap(phase),startseed,clean)
            a=time.perf_counter_ns();rep.update();assert snap(rep)==clean
            timings['repeat'].append(time.perf_counter_ns()-a)
            trial('clean',clean,startseed,clean)
            for label,obj in [('noise_off',noise),('wrong_rng',wrong),('random_lane',small)]:
                obj.update();trial(label,snap(obj),startseed,clean)
            trial('shared_rng',snap(wrong),badseed,snap(shared))
            trial('frozen',prev,startseed,clean)
            if matches:
                trial('matched_one',snap(single),startseed,clean)
                trial('matched_both',snap(both),startseed,clean)
    assert not any(stats['clean'][m] for m in modes)
    original=json.loads(Path('circle.json').read_text())
    for label,ref in original['trials'].items():
        for key,value in ref.items():
            if key in ('eligible','attempts','circle','repeat'):assert stats[label][key]==value,(label,key)
    result=dict(available=available,trials=stats,median_us={k:statistics.median(v)/1000 for k,v in timings.items()},
                sha256=hashlib.sha256(Path('q216d_fixed.py').read_bytes()).hexdigest())
    print(result);Path('selective.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()




