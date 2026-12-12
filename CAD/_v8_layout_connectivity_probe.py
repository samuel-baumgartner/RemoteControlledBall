import os,sys,json
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_simple,ballgen8_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=A.openDocument(str(R/os.environ.get('V8_LAYOUT_DIAGNOSTIC','revision_layout_v8/probe1/Ball_v8.FCStd')));p=b.P(d.Params);o=d.PendulumFrame
r={}
def put(n,s):
 r[n]={'valid':s.isValid(),'volume':s.Volume,'solids':[{'vol':q.Volume,'bounds':[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax]}for q in s.Solids]};(O/'connectivity.json').write_text(json.dumps(r,indent=2));s.exportBrep(str(O/(n+'.brep')))
sh=o.SourceBase.Shape.copy();put('SourceBase',sh);sh=b.sf_simple_swing_clearance(p,sh);put('swept',sh);sh=sh.cut(o.SourceMainSlots.Shape.copy());put('mainSlots',sh)
for n in sorted(k for k in o.PropertiesList if k.startswith('Addition')):
 q=getattr(o,n).Shape.copy();put(n+'_'+getattr(o,n).Name,q);sh=sh.fuse(q);put('sum_'+n,sh)
sh=sh.cut(o.SourceSwitchCuts.Shape.copy()).cut(o.SourceLidSlots.Shape.copy());put('initialFrame',sh)
root=b.box(-3.,3.,-34.8,24.2,58.5,60.4).fuse(b.box(-3.,3.,-34.8,-32.3,58.5,67.2));put('root',root);put('rooted_initialFrame',sh.fuse(root))
put('leftlid',b.arm_lid(p,-1));put('rightlid',b.arm_lid(p,1));put('mainDriveClearance',b.main_drive_clearance(p))
