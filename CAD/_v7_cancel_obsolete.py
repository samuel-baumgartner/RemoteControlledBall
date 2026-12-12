"""Cancel this V7 agent's one obsolete GUI process after checking its job ID."""
import os,signal
from pathlib import Path
job='20261031T180547-add813cc49c8'
matches=[]
for item in Path('/proc').iterdir():
 if not item.name.isdigit():continue
 try:
  cmd=(item/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
 except (FileNotFoundError,PermissionError,ProcessLookupError):continue
 if job in cmd and 'run_script.FCMacro' in cmd and ('FreeCAD ' in cmd or '/FreeCAD ' in cmd):
  matches.append((int(item.name),cmd))
if len(matches)!=1:
 raise RuntimeError('Expected exactly one owned obsolete FreeCAD process; found '+repr(matches))
pid,cmd=matches[0]
print('Verified obsolete V7 process',pid,cmd,flush=True)
# Recheck immediately before the signal to avoid PID reuse.
current=Path('/proc',str(pid),'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
if current!=cmd or job not in current:raise RuntimeError('Process identity changed')
os.kill(pid,signal.SIGTERM)
print('Sent SIGTERM only to owned obsolete V7 GUI PID',pid,flush=True)
