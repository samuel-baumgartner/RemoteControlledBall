"""Probe only the exposed CNC-stand corner obstructing the actual rail release."""
import os,sys,json,hashlib,itertools
from pathlib import Path
import FreeCAD as App
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path[:0]=[str(R/'tools')]
from parallel_collision import check_pairs
import v8_existing_mount_release_candidate as release
V=App.Vector;src=R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'
d=App.openDocument(str(src));p=bg.P(d.Params);old=d.PendulumFrame.Shape.copy()
b=bg.board(p,'cnc');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b)
top=n1+p.pcb_groove_fit+p.pcb_groove_depth+p.board_fit+p.tray_lip_thickness;edge=v1+p.board_fit+p.tray_wall
tool=bg.box(u0-.5,u1+.5,edge-.55,edge+.06,top-.4,top+.1)
frame=old.cut(tool);r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'tool_bounds':str(tool.BoundBox),'cnc_pcb_normal':[n0,n1],'old_frame_volume':old.Volume,'new_frame_volume':frame.Volume,'removed_mm3':old.Volume-frame.Volume,'new_material_mm3':frame.cut(old).Volume,'valid':frame.isValid(),'solids':len(frame.Solids),'release':[],'batches':{}}
def batch(label,sh,pairs,positive=False):
 rows=check_pairs(sh,pairs,workers=3);data=[{'a':a,'b':b,'volume':x.volume,'bounds':x.bounds}for(a,b),x in zip(pairs,rows)]
 if label=='frame_static':
  for x in data:
   if x['b'] in ('ShellRightJ','ShellLeftJ') and x['volume']>.001:
    prior=check_pairs({'old':old,'shell':ss[x['b']]},[('old','shell')],workers=1)[0]
    x['original_volume']=prior.volume
    bounds=x['bounds'];unchanged=abs(prior.volume-x['volume'])<1e-5 and x['volume']<.03 and (bounds[0]>80. or bounds[1]<-80.)
    x['accepted_unchanged_pole_surface_tolerance']=unchanged
 bad=[x for x in data if (x['volume']<.001 if positive else x['volume']>.001 and not x.get('accepted_unchanged_pole_surface_tolerance',False))]
 r['batches'][label]={'pairs':len(pairs),'pair_volumes':data,'bad':bad};print(label,'bad',bad,flush=True)
released=None
for delta in(0,.3,.6,.9,1.2):
 released=frame.copy()if not delta else release.stepdown(bg,p,frame.copy(),delta)
 r['release'].append({'delta':delta,'valid':released.isValid(),'solids':len(released.Solids),'volume_delta':released.Volume-frame.Volume})
physical=[]
import ast
for node in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical+=list(ast.literal_eval(node.value))
ss={n:d.getObject(n).Shape.copy()for n in physical};ss['PendulumFrame']=frame;batch('frame_static',ss,[('PendulumFrame',n)for n in ss if n!='PendulumFrame'])
for name in('GBoard_cnc','GBoard_stepdown'):
 b=bg.board(p,'cnc'if name.endswith('cnc')else'stepdown');sh={'frame':frame};pairs=[]
 for axis in range(3):
  for sign in(-1,1):
   key=str(axis)+':'+str(sign);a=[0,0,0];a[axis]=sign*.8;s=ss[name].copy();s.translate(bg.rot(b['th']).Rotation.multVec(V(*a)));sh[key]=s;pairs.append((key,'frame'))
 batch(name+'_capture',sh,pairs,True)
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GArmRetainerR','GArmRetainerL','GOutputSpacerR','GOutputSpacerL'}
sh=dict(ss);sh['released']=released;pairs=[]
for dist in(0,.2,.5,1,2,4,8,16,32,48,64,80,100):
 key=str(dist);s=ss['GBoard_stepdown'].copy();s.translate(V(-dist,0,0));sh[key]=s
 for n in set(ss)-external-{'GBoard_cnc','GBoard_stepdown','PendulumFrame'}:pairs.append((key,n))
 pairs.append((key,'released'))
batch('actual_stepdown_entry_CNC_removed',sh,pairs)
r['ready']=r['valid']and r['solids']==1 and r['new_material_mm3']<.001 and all(x['valid']and x['solids']==1 and abs(x['volume_delta'])<.02 for x in r['release'])and all(not b['bad']for b in r['batches'].values())
(O/'stepdown_relief_probe.json').write_text(json.dumps(r,indent=2));frame.exportBrep(str(O/'relieved_frame.brep'));print('RELIEF_READY',r['ready'],'removed',r['removed_mm3'],flush=True)
