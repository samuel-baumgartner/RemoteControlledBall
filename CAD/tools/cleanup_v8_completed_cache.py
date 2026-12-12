"""Remove only regenerable caches from exact completed V8 jobs owned here."""
from pathlib import Path
import shutil,subprocess
JOBS=['20261031T180459-c18d8a118215','20261031T191728-f93b9ddc3b8e','20261031T192838-0d8dfc53facd','20261031T192907-eeca8cbf6f29','20261031T193257-3ccb6e98ba4e','20261031T193447-7f8fbb318ec1','20261031T193638-bbf2e954538f','20261031T193854-cd560b51d225','20261031T193959-809254ad86f2','20261031T194058-900e9e3ea7d7','20261031T195128-d0b6d6984bc7','20261031T195154-36e206dc4434','20261031T195540-cc6279c5040a','20261031T195723-67db968da0d5','20261031T195805-8148d144b530','20261031T200111-4ab42699e584','20261031T200216-c726cdec6103','20261031T200525-6046018a8788','20261031T200732-a62447eb7070','20261031T200843-313893ee21f6','20261031T201332-6b3fd1f05d23']
base=Path('/home/ubuntu/remote-work-v2/jobs')
freed=0
for job in JOBS:
 unit='remote-work-'+job+'.scope'
 state=subprocess.run(['systemctl','show',unit,'--property=ActiveState','--value'],capture_output=True,text=True).stdout.strip()
 if state not in ('inactive','failed',''):raise RuntimeError('Refuse active/unknown job '+job+':'+state)
 folder=base/job
 for cache in [folder/'home'/'.cache',folder/'home'/'.var/app/org.freecad.FreeCAD/cache']:
  if not cache.exists():continue
  if not cache.resolve().is_relative_to(folder.resolve()):raise RuntimeError('Refuse cache outside exact owned job')
  size=sum(p.stat().st_size for p in cache.rglob('*') if p.is_file() and not p.is_symlink())
  shutil.rmtree(cache);freed+=size;print('Removed completed V8 cache',job,cache.name,size,flush=True)
print('Regenerable cache bytes removed',freed,flush=True)
