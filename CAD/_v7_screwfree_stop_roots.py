import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v3/Ball_v7.FCStd';d=App.openDocument(str(src));d.Params.ws_switch_z=-25.;p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
d.Params.ws_switch_z=-33.;oldheads=bg.switch_heads(bg.P(d.Params));d.Params.ws_switch_z=-25.;p=bg.P(d.Params);base=d.PendulumFrame.Shape.cut(oldheads);sh={'base':base};pairs=[]
for z in (-33.,-27.,-26.5,-26.,-25.,-24.,-23.,-22.):
 d.Params.ws_switch_z=z;p=bg.P(d.Params)
 for i,s in enumerate(bg.switch_heads(p).Solids):
  n='head'+str(i)+'z'+str(z);sh[n]=s;pairs.append((n,'base'))
 for side,sign in (('A',1),('B',-1)):
  a,h,xb0,xb1,wb=bg.switch_dims(p);pl=bg._placed(Part.makeCylinder(float(p.switch_plunger_diameter)/2,float(p.switch_plunger_height),App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(p,sign));n='plunger'+side+str(z);sh[n]=pl;q='cradle'+side+str(z);sh[q]=bg.ry(world(d.BatteryCase),sign*90);pairs.append((n,q))
rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds} for (a,b),q in zip(pairs,rr)];r={'ready':False,'rows':rows};(O/'v7_stop_roots.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
