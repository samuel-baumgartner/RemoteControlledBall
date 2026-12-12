"""Diagnose one actual mesh flag against saved frame and parametric XT stock."""
import os,json,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=A.openDocument(str(R/'revision_practical_v7/candidate/Ball_v7.FCStd'));p=b.P(d.Params);region=b.box(14.42,14.78,-10.35001,-4.74999,-54.08474,-52.69999);features={'leafR':b.integral_xt_leaf(p,1),'leafL':b.integral_xt_leaf(p,-1),'root':b.integral_xt_root(p),'Frame':d.PendulumFrame.Shape,'LegacyBody':b.xt60_cradle(p)[0],'LegacyHook':b.xt60_cradle(p)[2]};rows=[]
for n,q in features.items():
 bb=q.BoundBox;rows.append({'name':n,'bounds':[bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax],'volume':q.Volume,'flag_common':q.common(region).Volume})
r={'rows':rows,'dimensions':{k:v for k,v in b.integral_xt_dimensions(p).items()if k!='g'}};(O/'practical_tip_map_probe.json').write_text(json.dumps(r,indent=2));print(r,flush=True)
