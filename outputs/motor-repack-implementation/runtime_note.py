import FreeCAD as A,Part,sys,json,socket,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
paths=[R.parents[1]/'CAD/tools/parallel_collision.py',R.parent/'motor-clip-mounts/release_geometry.py',R.parent/'motor-clip-mounts/apply_motors.py']
j={'host':socket.gethostname(),'python':sys.version,'executable':sys.executable,'FreeCAD':A.Version(),'OCCT':str(Part.OCC_VERSION),'dependencies_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'rendered':False,'desktop_opened':False}
(R/'runtime.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j,indent=2))
