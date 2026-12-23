from pathlib import Path as P
import sys,json,hashlib
root=P(sys.argv[1]);c=root/'runs/confirmation';f=root/'frozen'
r=json.loads((c/'record.json').read_bytes());lock=json.loads((root/'runs/calibration/record.json').read_bytes())['lock']
assert all(hashlib.sha256((f/k).read_bytes()).hexdigest()==v for k,v in r['code'].items())
secret=(c/'test_secret_released.txt').read_text().splitlines()[0].split()[-1]
sys.path.insert(0,str(f))
import driver
i=int(sys.argv[2]);arm=lock['arms']['full']
_,out=driver.job(('test',secret,i,'uniform','full',arm['cfg'],arm['ridge'],{}))
score=next(iter(out['scores']['narma10|skip'].values()))
print(i,score,r['result']['per_seed_narma10']['full'][i])
assert abs(score-r['result']['per_seed_narma10']['full'][i])<1e-6
P('reconstructed_'+str(i)+'.json').write_text(json.dumps(out['narma10_pred']))
