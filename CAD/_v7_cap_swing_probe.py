"""Check cap screw stations against the corrected V7 cradle over swing."""
import os,sys,json
from pathlib import Path
import FreeCAD as App
import Part
import ballgen7_functional as bg
root=Path(__file__).resolve().parent;out=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(root/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(root/'Ball_v7.FCStd'));p=d.getObject('Params')
for name,value in {'ws_motor_y0':19.5,'battery_y0':-.3,'ws_shaft_length':23.5}.items():setattr(p,name,value)
cradle=bg.case_outer(bg.P(p)).cut(bg.case_cavity(bg.P(p))).fuse(bg.case_snap(bg.P(p)))
shapes={};pairs=[]
for label,angles in [('current',[0,100,180]),('alternative',[90,180,270])]:
 bg.cap_mount_points=lambda p,angles=angles:[bg.yz_point(p.side_holder_radius+2.75,a) for a in angles]
 shapes[label+'-bosses']=bg.cap_frame_mounts(bg.P(p))
 shapes[label+'-tabs']=Part.makeCompound([bg.cap_clip(bg.P(p),1),bg.cap_clip(bg.P(p),-1)])
for angle in (-90,-80,-75,-72,-60,0,60,72,75,80,90):
 key='cradle'+str(angle);shape=cradle.copy();shape.rotate(App.Vector(0,0,0),App.Vector(0,1,0),-angle);shapes[key]=shape
 for label in ('current','alternative'):
  for what in ('bosses','tabs'):pairs.append((key,label+'-'+what))
rs=check_pairs(shapes,pairs,workers=3)
report={'cradle_valid':cradle.isValid(),'cradle_solids':len(cradle.Solids),'hits':[{'moving':a,'fixed':b,'volume':r.volume,'bounds':r.bounds} for (a,b),r in zip(pairs,rs) if r.volume>.05],'pairs':len(pairs)}
(out/'v7_cap_swing_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
