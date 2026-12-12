"""Read-only diagnostic of the real saved paired main hooks/tongues."""
import os,json
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=A.openDocument(str(R/'revision_layout_v7/diagnostic_clock90/failed_diagnostic.FCStd'));p=b.P(d.Params)
frame=d.PendulumFrame.Source.Shape;r={};mr,c,w,zi,zo,yo,yedge=b.main_geom(p)
r['hooks']=[{'volume':q.Volume,'com':list(q.CenterOfMass),'in_raw_frame':b.rx(q,p.main_tilt).common(frame).Volume}for q in b.main_latch_hooks(p).Solids]
r['tongues']=[]
local=b.rx(frame,-p.main_tilt)
for sign in(-1,1):
 za,zb=(-zo-.1,-zi+p.latch_hook_depth+.2)if sign<0 else(zi-p.latch_hook_depth-.2,zo+.1)
 q=local.common(b.box(p.main_latch_x-p.latch_tongue_width/2,p.main_latch_x+p.latch_tongue_width/2,yedge-.1,yedge+p.latch_length,za,zb));r['tongues'].append({'sign':sign,'volume':q.Volume,'solids':len(q.Solids)})
(O/'hooks.json').write_text(json.dumps(r,indent=2));print(r,flush=True)
