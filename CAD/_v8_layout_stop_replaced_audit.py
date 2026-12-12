"""Stop only this agent's replaced private unbounded-delta diagnostic."""
import os,signal,time
from pathlib import Path
TARGET=b'20261102T235003-4798b8cead51'
found=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit()or int(p.name)==os.getpid():continue
 try:
  environment=(p/'environ').read_bytes()
  if TARGET not in environment:continue
  found.append(int(p.name))
 except(OSError,PermissionError):pass
print('Stopping replaced own-job processes:',found,flush=True)
for pid in found:
 try:os.kill(pid,signal.SIGTERM)
 except ProcessLookupError:pass
time.sleep(.5)
for pid in found:
 try:
  if TARGET in Path(f'/proc/{pid}/environ').read_bytes():os.kill(pid,signal.SIGKILL)
 except(OSError,ProcessLookupError):pass
