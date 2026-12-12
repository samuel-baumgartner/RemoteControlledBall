"""Locate rigid interference of inherited audit-only V8 release regions."""
import os,sys,json
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_screwfree as bg
from parallel_collision import check_pairs
V=App.Vector;d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params);frame=d.PendulumFrame.Shape.copy();sh={};pairs=[];meta={}
# Both plausible flat-rail roots; do not silently treat rigid stop as spring.
b=bg.board(p,'stepdown');u0,u1,v0,v1=bg.ends(b);ua=u0-p.board_fit-p.tray_wall;ub=u1+p.board_fit+p.tray_wall;vhat=bg.rot(b['th']).multVec(V(0,1,0))
for suffix,root in [('panel',ub-.5),('groove_end',u1+p.board_fit)]:
 rail=bg.placed(bg.rail_u(p,b,-1,ua,ub,True)[0].common(bg.box(ua-.1,root,-200,200,-200,200)),b['th']);material=frame.common(rail);background=frame.cut(rail)
 for delta in(.3,1.2):
  key='step_'+suffix+str(delta);M=App.Matrix();k=delta/(root-(u0-p.board_fit));M.A21=vhat.y*k;M.A31=vhat.z*k;M.A24=-vhat.y*k*root;M.A34=-vhat.z*k*root;sh[key]=material.transformGeometry(M);sh[key+'background']=background;pairs.append((key,key+'background'));out=background.fuse(sh[key]);meta[key]={'material_volume':material.Volume,'material_bbox':str(material.BoundBox),'material_solids':len(material.Solids),'out_valid':out.isValid(),'out_solids':len(out.Solids),'volume_delta':out.Volume-frame.Volume,'root_u':root}
# Actual generated finger parts vs rectangular neighboring stock at top end.
b=bg.board(p,'steck');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b);uc,hw,ve0,ve1,e0,e1=bg.esp_geom(p);f=p.pcb_groove_fit;bf=p.board_fit;sn=p.board_snap_height;lip0=e1+f;fv0=ve1+bf;fv1=fv0+1;hook_top=lip0+.4+sn+bf;nf=hook_top+.6;u_col=u0+p.pcb_groove_depth;parts=[]
for i,(ur,ue)in enumerate([(uc+6.6,uc+hw),(u_col+.6,uc-7.)]):
 lo=lambda n:ur+bg.ESP_FINGER_SLOPE*(n-n0)
 if ue<=lo(nf):continue
 sec=[(ur,n0),(ue,n0),(ue,nf),(lo(nf),nf)];reach=bg.prism(sec,'xz',ve1-sn-.5,fv1);part=bg.fuse([bg.prism(sec,'xz',fv0,fv1),bg.prism([(fv0+.01,lip0),(ve1-sn,lip0),(ve1-sn,lip0+.4),(fv0+.01,hook_top)],'yz',uc-30,uc+30).common(reach)]);parts.append(part)
 material=frame.common(bg.placed(part,b['th']));material.exportBrep(str(O/('esp_finger'+str(i)+'.brep')));meta['espFinger'+str(i)]={'intended_volume':part.Volume,'actual_volume':material.Volume,'actual_solids':len(material.Solids),'actual_bbox':str(material.BoundBox),'local_u_range':[ur,ue],'root_n0':n0,'nf':nf}
r={'meta':meta,'rows':[]};rr=check_pairs(sh,pairs,workers=2);r['rows']=[{'a':a,'b':b,'volume':x.volume,'bounds':x.bounds}for(a,b),x in zip(pairs,rr)];(O/'release_roi_readonly.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
