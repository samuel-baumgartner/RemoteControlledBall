"""Actual old ESP top fingers: root-fixed, material-conserving release."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);bb=b.board(p,'steck');u0,u1,v0,v1=b.ends(bb);n0,n1=b.pcb_n(p,bb);uc,hw,ve0,ve1,e0,e1=b.esp_geom(p);f,bf,sn,gd=p.pcb_groove_fit,p.board_fit,p.board_snap_height,p.pcb_groove_depth;lip0=e1+f;fv0,fv1=ve1+bf,ve1+bf+1;hook_top=lip0+.4+sn+bf;nf=hook_top+.6;root=n0+b.ESP_WEB;u_col=u0+gd;pieces=[]
for ur,ue in((uc+6.6,uc+hw),(u_col+.6,uc-7)):
 lo=ur+b.ESP_FINGER_SLOPE*(nf-n0)
 if ue<=lo:continue
 sec=[(ur,n0),(ue,n0),(ue,nf),(lo,nf)];reach=b.prism(sec,'xz',ve1-sn-.5,fv1);body=b.prism(sec,'xz',fv0,fv1);hook=b.prism([(fv0+.01,lip0),(ve1-sn,lip0),(ve1-sn,lip0+.4),(fv0+.01,hook_top)],'yz',uc-30,uc+30).common(reach);pieces.append(body.fuse(hook))
named=b.fuse(pieces).common(b.box(-100,100,-100,100,root,nf+.1))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
frame=world('PendulumFrame');raw=frame.copy();raw.rotate(V(),V(1,0,0),bb['th']);leaf=raw.common(named);background=raw.cut(named);r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'root_normal_mm':root,'tip_normal_mm':nf,'selected_actual_leaf_volume_mm3':leaf.Volume,'selected_solids':len(leaf.Solids),'states':[],'batches':{},'protocol':{}}
def write():(O/'esp_release_probe.json').write_text(json.dumps(r,indent=2))
def release(amount):
 if amount==0:return frame.copy()
 M=A.Matrix();M.A23=amount/(nf-root);M.A24=-amount*root/(nf-root);q=background.fuse(leaf.transformGeometry(M));q.rotate(V(),V(1,0,0),-bb['th']);return q
for amount in(0.,.3,.6,.9,1.2,1.5,1.8,2.1,2.4,2.8,3.):
 q=release(amount);r['states'].append({'release_topV_mm':amount,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta':q.Volume-frame.Volume});write()
# Also measure actual upper/lower main catch material, without assuming it
# survived the side-hatch cutter at its nominal width.
rawmain=frame.copy();rawmain.rotate(V(),V(1,0,0),-p.main_tilt);_,_,_,zi,zo,yo,yedge=b.main_geom(p);xa=p.main_latch_x-p.latch_tongue_width/2;xb=p.main_latch_x+p.latch_tongue_width/2;r['main_catch_sections']={}
for sg in(-1,1):
 za,zb=sorted((sg*(zi-p.latch_hook_depth-.15),sg*(zi+p.latch_tongue_thickness+.15)));q=rawmain.common(b.box(xa-.01,xb+.01,yedge-2,yedge+p.latch_length,za,zb));r['main_catch_sections'][str(sg)]={'volume':q.Volume,'solids':len(q.Solids),'bounds':str(q.BoundBox)if not q.isNull()else None}
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GOutputSpacerR','GOutputSpacerL'}
physical=set()
import ast
for node in ast.parse((R/'_v8_layout.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):physical.update(ast.literal_eval(node.value))
ss={n:world(n)for n in physical};pivot=b.rot(bb['th']).multVec(V(uc,ve0-.5,e1))
def batch(label,sh,pairs):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.01];r['batches'][label]={'passed':not hits,'rows':rows,'hits':hits};write();print(label,len(hits),flush=True)
for rel in(2.8,):
 for hinge in(5.,):
  blockers=physical-external-{'GBoard_cnc','GBoard_stepdown','GBoard_steck','PendulumFrame'};sh={n:ss[n]for n in blockers};sh['releasedFrame']=release(rel);pairs=[]
  poses=[(a,0.,0.)for a in [hinge*i/20 for i in range(21)]]+[(hinge,v,0.)for v in(.1,.3,.5,0.7,0.8,0.9,1.)]+[(hinge,1.,v)for v in(.2,.5,1.,2.,4.,8.,16.,32.,60.)]
  for i,(a,lift,out)in enumerate(poses):
   key='board'+str(i);q=ss['GBoard_steck'].copy();q.rotate(pivot,V(1,0,0),a);q.translate(b.rot(bb['th']).Rotation.multVec(V(0,lift,out)));sh[key]=q;pairs.extend((key,n)for n in blockers|{'releasedFrame'})
  batch('hinge'+str(hinge)+'_lift1_pull60_release'+str(rel),sh,pairs)
r['ready']=all(q['valid']and q['solids']==1 and abs(q['volume_delta'])<.02 for q in r['states'])and any(q['passed']for q in r['batches'].values());r['protocol']={'pivot_world':list(pivot),'hinge_deg':5.,'localV_lift_mm':1.,'normal_pull_mm':60.,'release_direction':'actual two top fingers +localV/world+Z, rooted at backingweb normal','release_mm':next((float(k.split('release')[1])for k,v in r['batches'].items()if v['passed']),None),'physical_strength':'Geometric release only; printed force/fatigue needs prototype.'};write();print('ESP_RELEASE_READY',r['ready'],flush=True)
