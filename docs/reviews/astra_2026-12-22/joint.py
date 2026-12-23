from pathlib import Path
import json
src=Path('neuralese-mirror/code/q216d_mirror_monitor.py').read_text(encoding='utf8')
src=src.split('res = {s: run(s)')[0].replace('s = scores(observe(faulty, m), parts)','delta = observe(faulty, m); s = scores(delta, parts)').replace('for i, p in enumerate(parts):','for i, p in enumerate(parts[:1]):').replace('for i in range(20)]','for i in range(1)]')
src=src.replace('if where is not None:', '''if where is not None:
            hit=s["q216d_groups"]>thr["q216d_groups"]
            ok=(delta.reshape(NT, NG, GW)**2).mean(-1).argmax(1)%12==where
            r["joint"]=int((hit&ok).sum())''')
exec(src)
raw=json.load(open('neuralese-mirror/results/q216d_monitor_results.json'))
for seed in SEEDS:
 a=run(seed)
 for f in ['F2_density_swap','F3_group_scramble']:
  for k in ['q216d_groups','q216d_localization']:assert a[f][k]==raw['runs'][str(seed)][f][k]
  print(seed,f,a[f]['joint'])
