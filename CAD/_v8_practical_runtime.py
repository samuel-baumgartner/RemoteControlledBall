"""Read-only runtime diagnostics restricted to this practical candidate's own jobs."""
from pathlib import Path
import os,json
jobs={'20261103T174602-7c2d610a0dda','20261103T180702-d504a51a9f5a'};rows=[];uptime=float(Path('/proc/uptime').read_text().split()[0]);hz=os.sysconf('SC_CLK_TCK')
for path in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  command=path.read_bytes().replace(b'\0',b' ').decode(errors='replace');matches=[j for j in jobs if j in command]
  if not matches or 'freecad'not in command.lower():continue
  fields=path.with_name('stat').read_text().split();rows.append({'pid':int(path.parent.name),'job':matches,'state':fields[2],'cpu_seconds':(int(fields[13])+int(fields[14]))/hz,'elapsed_seconds':uptime-int(fields[21])/hz,'command':command[:300]})
 except(OSError,ValueError):pass
print(json.dumps(rows,indent=2),flush=True)
