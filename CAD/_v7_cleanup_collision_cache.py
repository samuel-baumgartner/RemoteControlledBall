"""Remove only this V7 agent's finished private collision scratch, never inputs/results."""
from pathlib import Path
import os,subprocess,shutil,json,sys
OWN=['20261031T194954-da4bcd3d65e3','20261031T200015-1b595df95399','20261031T200230-e5fb27ef5264','20261031T201536-c7017667c047','20261031T203348-e21ff2580c98','20261031T200843-7f18bca1a307','20261031T194027-aba2b211874e','20261031T194809-d4bf93746426','20261031T194856-c1d93b226464']
rows=[]
for job in OWN:
 unit='remote-work-'+job+'.scope';state=subprocess.run(['systemctl','show',unit,'--property=ActiveState'],capture_output=True,text=True).stdout.strip()
 if state!='ActiveState=inactive' and state!='ActiveState=failed':rows.append({'job':job,'skip':state});continue
 live=[]
 for item in Path('/proc').iterdir():
  if not item.name.isdigit():continue
  try:cmd=(item/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
  except (OSError,ProcessLookupError):continue
  if job in cmd:live.append(int(item.name))
 if live:rows.append({'job':job,'skip_live_pids':live});continue
 base=Path('/home/ubuntu/remote-work-v2/jobs')/job
 for path in base.rglob('cad-collisions'):
  if path.is_symlink() or path.parent.name!='.cache' or not path.resolve().is_relative_to(base.resolve()) or any(x in path.parts for x in ('inputs','outputs')):continue
  size=sum(p.stat().st_size for p in path.rglob('*') if p.is_file() and not p.is_symlink())
  row={'job':job,'path':str(path),'bytes':size,'deleted':False}
  if '--delete' in sys.argv:shutil.rmtree(path);row['deleted']=True
  rows.append(row)
print(json.dumps(rows),flush=True)
