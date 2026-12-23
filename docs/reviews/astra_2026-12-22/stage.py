from pathlib import Path
import json,shutil,sys,subprocess,tempfile
study=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 f=root/'frozen'
 f.mkdir()
 for k in ['freeze.json',*json.loads((study/'freeze.json').read_bytes())]:
  shutil.copyfile(study/k,f/k)
 shutil.copytree(study/'runs',root/'runs')
 audit=root/'runs/confirmation/astra_audit'
 name='narma10_full_predictions_reconstructed.json'
 vectors=json.loads((audit/name).read_bytes())
 for i in range(3):
  (root/f'reconstructed_{i}.json').write_text(json.dumps(vectors[str(i)]))
 subprocess.run([sys.executable,'-B',str(audit/'reservoir_verify.py'),str(root)],cwd=root,check=True)
 assert vectors==json.loads((root/name).read_bytes())
 print("Merged archive vectors match")
