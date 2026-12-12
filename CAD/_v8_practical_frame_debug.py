"""Direct source-operand frame construction diagnostic; no native Shape writes."""
import os,sys,json,hashlib,time
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);src=R/'revision_practical_v8/debug_invalid_180702/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);o=d.PendulumFrame;rows=[]
def record(n,s):
 row={'stage':n,'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'bounds':str(s.BoundBox),'pieces':[{'volume':q.Volume,'COM':list(q.CenterOfMass),'bounds':str(q.BoundBox)}for q in s.Solids]};rows.append(row);(O/'frame_debug.json').write_text(json.dumps({'rows':rows,'candidate_source_sha256':hashlib.sha256(Path(b.__file__).read_bytes()).hexdigest()},indent=2));print('FRAME_STAGE',n,row['valid'],row['solids'],row['volume'],flush=True)
for n in('PendulumSolids','PendulumCutters','PendulumFrameCut','PendulumBallSpace'):
 record('upstream:'+n,d.getObject(n).Shape)
 for child in getattr(d.getObject(n),'Shapes',[]):record('child:'+child.Name,child.Shape)
for n in('PendulumTrimmed','GCapMounts','GCableRibs','GMainLatchHooks','GLidCounterfaces','GPCBBridges','GMainForkSlots','GLidSlots'):record('source:'+n,d.getObject(n).Shape)
sh=o.SourceBase.Shape.copy();record('base',sh);sh=b.sf_simple_swing_clearance(p,sh);record('sweep',sh);sh=sh.cut(o.SourceMainSlots.Shape.copy());record('main_slots',sh)
for n in sorted(n for n in o.PropertiesList if n.startswith('Addition')):
 addition=getattr(o,n).Shape.copy();row={'addition':n,'source':getattr(o,n).Name,'prior_common_mm3':sh.common(addition).Volume};print('ADDITION',row,flush=True);sh=sh.fuse(addition);record(n,sh)
sh=sh.cut(o.SourceSwitchCuts.Shape.copy()).cut(o.SourceLidSlots.Shape.copy());record('switch_and_lid_cuts',sh);sh=sh.fuse(b.layout_cnc_root(p));record('cnc_root',sh);sh.exportBrep(str(O/'frame_first_stage.brep'))

base=d.PendulumSolids.Shape.copy();record('manualBase',base)
for cutter in d.PendulumCutters.Shapes:
 print('CUTTER',cutter.Name,flush=True)
 base=base.cut(cutter.Shape.copy());record('sequential:'+cutter.Name,base)
 if base.Volume<1e-6:break
base=base.common(d.PendulumBallSpace.Shape.copy());record('manualSphericalTrim',base)
