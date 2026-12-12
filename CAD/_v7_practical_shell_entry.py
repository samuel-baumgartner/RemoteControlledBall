"""Actual unchanged V2 half-shell entry over the proposed complete cap shapes."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));sh={}
for side in('R','L'):
 o=d.getObject('Cap'+side);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;sh['Cap'+side]=q
pairs=[]
for side,sign in(('Right',1),('Left',-1)):
 o=d.getObject('Shell'+side+'J');q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement
 for dist in(0.,.1,.2,.5,1.,2.,3.,5.,8.,12.,20.,35.,50.,70.,100.,150.):
  key=side+str(dist);sh[key]=q.copy();sh[key].translate(V(sign*dist,0,0));pairs.extend((key,'Cap'+cap)for cap in('R','L'))
rr=check_pairs(sh,pairs,workers=2);rows=[dict(a=a,b=bb,volume=v.volume,bounds=v.bounds)for(a,bb),v in zip(pairs,rr)];r={'ready':len(rr)==len(pairs)and not any(q['volume']>.01 for q in rows),'complete':len(rr)==len(pairs),'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'rows':rows,'hits':[q for q in rows if q['volume']>.01]};(O/'practical_shell_entry.json').write_text(json.dumps(r,indent=2));print('SHELL_OVER_CAP_ENTRY',r['ready'],r['hits'],flush=True)
