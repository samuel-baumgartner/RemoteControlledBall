from build import *
from parallel_collision import check_pairs
import traceback
r={'passed':False,'failures':[],'intentional_contacts':[],'analytic_sphere_rejects':0,'analytic_minimum_norm_mm':{}}
try:
 d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));m=d.Motion;k=json.loads((ROOT/'kinematics.json').read_text());m.chassis_angle=0
 for lo in ['r','l']:
  for p in ['arm_angle','elbow_pitch','elbow_fold']:setattr(m,p+'_'+lo,0)
 d.recompute();src=A.openDocument(str(SOURCE))
 env=json.loads((ROOT/'input/visible.json').read_text())+['HousingR','HousingL','GAxleClampR','GAxleClampL']
 allnew=set(n for g in k['groups'].values() for ls in g.values() for n in ls)|{'GArmR','GArmL','Compact_pin1_R','Compact_pin1_L','Compact_retainer1_R','Compact_retainer1_L','Compact_clamp_R','Compact_clamp_L'}
 def world(o):
  z=o.Shape.copy();z.Placement=o.getGlobalPlacement();return z
 envnames=[n for n in env if n not in allnew and d.getObject(n) and hasattr(d.getObject(n),'Shape') and d.getObject(n).Shape.Solids]
 shapes={};envboxes={};envradii={}
 for angle in [0,60]:
  for lo in ['r','l']:setattr(m,'arm_angle_'+lo,angle)
  d.recompute()
  for n in envnames:
   key=n+'@'+str(angle);shapes[key]=world(d.getObject(n));box=shapes[key].BoundBox;envboxes[key]=box
   envradii[key]=97.5 if n in ['ShellRightJ','ShellLeftJ'] else max(math.sqrt(x*x+y*y+z*z) for x in [box.XMin,box.XMax] for y in [box.YMin,box.YMax] for z in [box.ZMin,box.ZMax])
 for lo in ['r','l']:setattr(m,'arm_angle_'+lo,0)
 d.recompute()
 amin=min(116,116*math.cos(math.radians(50))+H.dot(U)*math.sin(math.radians(50)))
 pairs=[];tags=[]
 for side in ['R','L']:
  g=k['groups'][side];g['shoulder']+=['GArm'+side,'Compact_pin1_'+side,'Compact_retainer1_'+side,'Compact_clamp_'+side]
  for fr,ls in g.items():
   for n in ls:
    base=neutral(d.getObject(n))
    if n=='GArm'+side:base=base.cut(neutral(src.getObject(n)))
    if n in ['Cord_root_output_'+side,'Cord_fold_output_'+side]:
     # Preserve and bound existing motor internals below103 and original outer-bearing fit through103.08.
     tool=Part.makeBox(196.9,600,600,V(103.1 if side=='R' else -300,-300,-300))
     base=base.common(tool)
     r['intentional_contacts'].append({'part':n,'domain':'abs(x)<103.1','reason':'unchanged original actuator internals below103 plus original outer-bearing fit x101..103.08; integrity proof compares all retained motor geometry through104. External source stubs/couplers checked without this exclusion.'})
    xb=base.BoundBox;xx=xb.XMin if side=='R' else -xb.XMax
    minnorm=amin+xx-116 if fr in ['root','fore'] else xx
    r['analytic_minimum_norm_mm'][n]=minnorm
    # Cords and conservative contact envelopes are included against chassis keepouts.
    for q,f,b in ([(q,f,0) for q in range(0,51,5) for f in range(-35,36,5)] if fr=='fore' else [(q,0,0) for q in range(0,51,5)] if fr in ['root','drive_root'] else [(0,f,0) for f in range(-35,36,5)] if fr=='drive_fold' else [(0,0,0)])+[(25,-20,60),(50,35,60),(50,-35,60)]:
     B=rt(V(),X,b);P=B*rt(getattr(m,'Joint1Pivot'+side),getattr(m,'Joint1Axis'+side),q);F=P*rt(getattr(m,'Joint2Pivot'+side),X,f)
     tr={'shoulder':B,'root':P,'fore':F,'drive_root':rt(V(),X,b-RR/RM*q),'drive_fold':rt(V(),X,b+RF/MF*f)}[fr]
     key=n+str((q,f,b));z=base.copy();z.Placement=tr;shapes[key]=z;box=z.BoundBox
     for en in envnames:
      enkey=en+'@'+str(b)
      if minnorm>envradii[enkey]+1e-6:r['analytic_sphere_rejects']+=1;continue
      if en=='GElbow'+side and n in ['Cord_root_output_'+side,'Cord_fold_output_'+side]:
       r['intentional_contacts'].append({'pair':[n,en],'reason':'unchanged original actuator rotor/stator assembly, bounded to x<103; preservation checked separately'});continue
      if n=='Cord_fold_output_'+side and en=='GSideExt'+side:
       r['intentional_contacts'].append({'pair':[n,en],'reason':'unchanged source outer bearing/shaft nominal fit, intersection x101..103.08 preserved'});continue
      if envboxes[enkey].intersect(box):pairs.append((key,enkey));tags.append((n,en,q,f,b))
 print('environment active',len(pairs),flush=True)
 results=check_pairs(shapes,pairs,workers=8,log=lambda x:print(x,flush=True))
 r['failures']=[{'pose_pair':t,'volume':v.volume} for t,v in zip(tags,results) if v.volume>1e-5];r['passed']=not r['failures'];r['pairs']=len(pairs)
except Exception:r['exception']=traceback.format_exc()
(ROOT/'environment.json').write_text(json.dumps(r,indent=2))
