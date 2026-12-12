"""Actual ESP lower-lip pivot path beneath the fixed winding platform."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/os.environ.get('V7_LAYOUT_NATIVE','revision_layout_v7/prototype10/Ball_v7.FCStd');d=A.openDocument(str(src));p=b.P(d.Params);physical=set()
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
sh={n:world(n)for n in physical};frame=sh['PendulumFrame'];leaf=d.GESPEntryLeaf.Shape.copy();released=frame.cut(leaf).fuse(b.sf_esp_leaf(p,.9));sh['released_frame']=released
r={'ready':False,'diagnostic_only':src.parent.name!='candidate','candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'released_frame':{'valid':released.isValid(),'solids':len(released.Solids),'volume_delta_mm3':released.Volume-frame.Volume},'trials':[]}
external={'ShellRightJ','ShellLeftJ','GArmR','GArmL','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmSpacerR','GArmSpacerL'}
# CNC/stepdown fitted afterwards; include all already installed motors/switches.
blockers=physical-external-{'GBoard_steck','GBoard_cnc','GBoard_stepdown','PendulumFrame'}|{'released_frame'}
for lift in(2.,):
 for ang in(0.,):
  ss=dict(sh);pairs=[];states=[];stock=sh['GBoard_steck'];bb=stock.BoundBox;pivot=V(0,bb.YMax,bb.ZMin+lift)
  paths=[(z,0.,0.)for z in(0.,.5,1.,lift)]+[(lift,a,0.)for a in(0.,ang/3,2*ang/3,ang)]+[(lift,ang,dist)for dist in(0.,.5,1.,2.,4.,8.,16.,32.,60.)]
  for i,(dz,deg,dy)in enumerate(paths):
   key=f'pose{i}';q=stock.copy();q.translate(V(0,0,dz))
   if deg:q.rotate(pivot,V(1,0,0),deg)
   q.translate(V(0,-dy,0));ss[key]=q
   for other in blockers:pairs.append((key,other))
  rr=check_pairs(ss,pairs,workers=3);hits=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)if v.volume>.01];r['trials'].append({'lift_mm':lift,'angle_deg':ang,'count':len(rr),'hits':hits,'ready':not hits});(O/'esp_pivot_probe.json').write_text(json.dumps(r,indent=2));print('ESP',lift,ang,len(hits),hits[:3],flush=True)
r['ready']=r['released_frame']['valid']and r['released_frame']['solids']==1 and abs(r['released_frame']['volume_delta_mm3'])<.02 and any(q['ready']for q in r['trials']);(O/'esp_pivot_probe.json').write_text(json.dumps(r,indent=2))
