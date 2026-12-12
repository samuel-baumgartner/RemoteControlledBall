"""Read-only service-path search on frozen V8 native material."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
r={'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'bay':b.bay_geom(p),'xt60':b.xt60_geom(p),'bounds':{},'gate_paths':{}};ss={n:world(n)for n in('PendulumFrame','GXT60','Battery','SideMotorL','SideMotorR','GArmLidL','GArmLidR')}
for n,s in ss.items():q=s.BoundBox;r['bounds'][n]=[q.XMin,q.XMax,q.YMin,q.YMax,q.ZMin,q.ZMax]
def write():(O/'service_probe.json').write_text(json.dumps(r,indent=2))
write()
for offset in(-.25,):
 sh=dict(ss);pairs=[];poses=[(0.,0.,x)for x in(0.,.1,.2,.3,.5)]+[(0.,offset*i/4,.5)for i in range(5)]+[(x,offset,.5)for x in(.1,.3,.5,1.,2.,4.,6.,8.,10.)]+[(10.,offset,x)for x in(2.,4.,8.,16.,24.,40.)]
 for i,(slide,side,lower)in enumerate(poses):
  raw=b.sf_xt60_gate_raw(b.xt60_geom(p),p,1.);raw.translate(V(0,-slide,-lower));q=b._xt60_centered(p,raw);q.translate(V(0,side,0));key='gate'+str(i);sh[key]=q;pairs.extend((key,n)for n in ss)
 rr=check_pairs(sh,pairs,workers=2);hits=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)if v.volume>.01];r['gate_paths'][str(offset)]={'ready':not hits,'hits':hits};write();print('gate',offset,len(hits),flush=True)
