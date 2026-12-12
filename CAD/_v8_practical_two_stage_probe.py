"""Fast full-spool stock motor/connector/pinion and lid two-stage path probe."""
import os,sys,json,ast,itertools
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v8.FCStd'));d.Params.side_winder_x=45.5;d.Params.side_winder_length=19.;d.Params.main_winder_x=53.5;d.Params.main_winder_y0=-15.7;d.Params.main_winder_y1=-3.7;p=b.P(d.Params)
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
sh={n:world(n)for n in('PendulumFrame','SideMotorR','SideMotorL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','MainMotor','MainGear')};sh['PendulumFrame']=sh['PendulumFrame'].cut(world('GCableRibs'),1e-8).cut(world('GCapMounts'),1e-8).fuse(b.simple_cap_mounts(p)).cut(b.simple_cap_window_tools(p));coils=[]
for name,q in zip(('R','L','Main'),b.simple_winder_parts(p)):sh['FullSmoothSpool'+name]=q;coils.append('FullSmoothSpool'+name);sh['PendulumFrame']=sh['PendulumFrame'].fuse(q)
pairs=[]
for side,sg in(('R',1),('L',-1)):
 for n,height in[('SideMotor'+side,40.),('GArmPinion'+side,40.),('Lid'+side,20.)]:
  q0=b.sf_lid_released(p,sg,1.3)if n.startswith('Lid')else sh[n]
  for phase in('approach','lower'):
   for dist in(0.,.2,.5,1.,2.,4.,6.,8.,12.,16.,20.,24.,32.,40.,60.,85.):
    if phase=='lower'and dist>height:continue
    q=q0.copy();q.translate(V(0,-dist,height)if phase=='approach'else V(0,0,dist));key=n+phase+str(dist);sh[key]=q;pairs.extend((key,k)for k in['PendulumFrame']+coils)
for dist in(0.,.2,.5,1.,2.,3.,4.,6.,8.,12.,16.,24.,32.,40.,60.,85.):
 for n in('MainMotor','MainGear'):
  q=sh[n].copy();q.translate(A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-dist,0)));key=n+'ActualEntry'+str(dist);sh[key]=q;pairs.extend((key,k)for k in coils)
rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.02];r={'ready':not hits,'preflight_only':True,'rows':rows,'hits':hits,'pair_count':len(rows),'scope':'Original actual fixed stock/connector/pinion geometry; exact complete new smooth spools plus original Frame with only explicit spool/cap source substitutions. Final full normally recomputed native must repeat exact gates.'};(O/'two_stage_probe.json').write_text(json.dumps(r,indent=2));print('TWO_STAGE_FULL_SPOOLS',r['ready'],'hits',hits,flush=True)
