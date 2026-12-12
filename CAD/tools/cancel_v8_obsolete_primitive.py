"""Cancel this agent's single obsolete validation scope after exact job/PID checks."""
from pathlib import Path
import subprocess

JOB='20261101T013120-bf01e3ad3411'
UNIT='remote-work-'+JOB+'.scope'
result=subprocess.run(['systemctl','show',UNIT,'--property=Id,ActiveState,ControlGroup'],capture_output=True,text=True)
props=dict(line.split('=',1) for line in result.stdout.splitlines() if '=' in line)
if props.get('Id')!=UNIT or props.get('ActiveState')!='active':
    print('Refused signal: exact owned scope is no longer active.',props,flush=True)
    raise SystemExit(0)
group=props.get('ControlGroup','')
if not group.endswith('/'+UNIT):
    raise RuntimeError('Refused: scope cgroup does not match exact owned job ID')
root=Path('/sys/fs/cgroup')/group.lstrip('/')
pids=set()
for listing in [root/'cgroup.procs',*root.glob('**/cgroup.procs')]:
    try:pids.update(int(x) for x in listing.read_text().split())
    except FileNotFoundError:pass
matches={}
for pid in pids:
    try:
        cmd=Path('/proc')/str(pid)/'cmdline';text=cmd.read_bytes().replace(b'\0',b' ').decode(errors='replace')
        if JOB in text:matches[pid]=text
    except FileNotFoundError:pass
if not matches:
    print('Refused signal: no live PID contains the exact owned job marker.',flush=True)
    raise SystemExit(0)
for pid,old in matches.items():
    current=(Path('/proc')/str(pid)/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
    if current!=old:raise RuntimeError('Refused: verified PID changed before cancellation')
print('Stopping exact owned scope',UNIT,'verified PID markers',sorted(matches),'scope PID count',len(pids),flush=True)
subprocess.run(['sudo','systemctl','stop',UNIT],check=True)
print('Stopped only obsolete V8 validation scope',JOB,flush=True)
