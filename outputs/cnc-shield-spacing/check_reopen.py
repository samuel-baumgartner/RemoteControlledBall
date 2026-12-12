import json,hashlib
from pathlib import Path
import FreeCAD as A
from preservation import snapshot,compare
from apply_shields import ROOT
j=json.loads((ROOT/'application.json').read_text());d=A.openDocument(j['output']);src=A.openDocument(j['input'])
errors=compare(d,snapshot(src),{('GCncShield1','Placement'),('GCncShield2','Placement'),('PendulumFrame','Shape')})
r={'passed':not errors,'unrelated_object_errors':errors,'checked_objects':len(src.Objects),'input_sha256':hashlib.sha256(Path(j['input']).read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(Path(j['output']).read_bytes()).hexdigest()}
(ROOT/'reopen-preservation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2),flush=True)
