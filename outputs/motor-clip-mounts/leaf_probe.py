import FreeCAD as A,Part,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'CAD/generator'))
import ballgen9_integral as b
from apply_motors import world
D=A.openDocument(str(ROOT.parent/'cnc-shield-spacing/Ball_v8_spatial_elbows_connected.FCStd'));p=b.P(D.Params)
r={}
for n,fn in [('ws',lambda v:b.integral_ws_top_latches(p,v)),('lid',lambda v:b.sf_lid_leaves(p,v))]:
 s=fn(0);t=fn(3.2 if n=='ws' else 1.3);target=world(D.BatteryCase if n=='ws' else D.GArmLidR)
 r[n]={'v':s.Volume,'common':s.common(target).Volume,'bounds':str(s.BoundBox),'params':b.ws_geom(p) if n=='ws' else b.arm_hatch_geom(p)}
 s.exportBrep(str(ROOT/(n+'-leaves-neutral.brep')));t.exportBrep(str(ROOT/(n+'-leaves-deflected.brep')))
(ROOT/'leaf-probe.json').write_text(json.dumps(r,indent=2));print(r)
