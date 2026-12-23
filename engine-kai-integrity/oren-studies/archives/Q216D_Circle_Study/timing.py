from circle import *
samples=collections.defaultdict(list)
r=random.Random(931)
for s in range(8):
    t=Q.Thruster(1900+s);rep=Q.Thruster(1900+s)
    for _ in range(150):
        old=snap(t);seed=t.rng.s;t.update();new=snap(t)
        modes=['alias','bound','circle','repeat'];r.shuffle(modes)
        for mode in modes:
            start=time.perf_counter_ns()
            if mode=='repeat':
                rep.update();ok=snap(rep)==new
            else:ok=check(old,new,seed,mode)
            samples[mode].append(time.perf_counter_ns()-start)
            assert ok
data={m:statistics.median(v)/1000 for m,v in samples.items()}
print(data);Path('timing_us.json').write_text(json.dumps(data,indent=2))
