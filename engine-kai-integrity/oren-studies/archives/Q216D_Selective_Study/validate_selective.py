from selective_study import *
def run():
    rng=random.Random(33015)
    results=collections.defaultdict(collections.Counter)
    def trial(name,out):
        r=results[name];r['attempts']+=1
        if name not in ('clean','large_clock') and out==new:return
        r['evaluated']+=1
        for m in ('circle','original','original16','aligned'):
            r[m]+=not check(old,out,seed,m,n,t0)
    for s in range(12):
        t=Q.Thruster(39000+s,phase_offset=str(7*s+2 if s<8 else 10**(s-5)))
        for step in range(150):
            old=snap(t);seed=t.rng.s;n=t.n;t0=t.t0
            if s<8:
                k=rng.randrange(12)
                reps=[8-j if z[0] else j for j,z in enumerate(old[k])]
                lanes=[(k,j) for j in idx if reps[j] in (1,2)]
                wave=[(k,j) for j in idx if reps[j] in (1,2,3)]
                if lanes:
                    bad=copy.deepcopy(t);perturb(bad,lanes);bad.update()
                if wave:
                    phase=copy.deepcopy(t)
                    for i,j in wave:phase.densities[i].dims[j].params.phi+=fix(1,1000)
                    phase.update()
                modes=['circle','alias','bound'];rng.shuffle(modes)
            t.update();new=snap(t)
            trial('clean' if s<8 else 'large_clock',new)
            if s<8:
                if lanes:trial('cosine_bias',snap(bad))
                if wave:trial('phase',snap(phase))
    assert results['cosine_bias']['circle']==701 and results['cosine_bias']['evaluated']==1062
    print(results);Path('validation.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':run()
