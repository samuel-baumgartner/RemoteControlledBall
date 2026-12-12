"""Pressed-plunger installation and exposed release of stock switches."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v4/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params);physical=set()
for n in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE')for t in n.targets):physical.update(ast.literal_eval(n.value))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
sh={n:world(d.getObject(n))for n in physical};pairs=[];tools=[]
for side,sign in (('A',1),('B',-1)):
 a,h,xb0,xb1,wb=bg.switch_dims(p);M=bg.stop_matrix(p,sign);pl=bg._placed(Part.makeCylinder(float(p.switch_plunger_diameter)/2,float(p.switch_plunger_height),App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),M);body=sh['GSwitch'+side].cut(pl);pressed=pl.copy();pressed.translate(App.Vector(0,0,.4));pressed=body.fuse(pressed)
 for dist in (0.,.2,.5,1.,2.,3.,5.,10.,20.,35.,60.):
  key='switch-entry'+side+str(dist);s=pressed.copy();s.translate(App.Vector(0,dist,0));sh[key]=s
  for other in physical-{'GSwitch'+side,'ShellRightJ','ShellLeftJ'}:pairs.append((key,other))
 c=M.multVec(App.Vector(0,0,0));key='switch-release-tool'+side;sh[key]=Part.makeCylinder(.65,c.z+10.,App.Vector(c.x,c.y,-10.));tools.append(key)
 for other in physical-{'GSwitch'+side,'ShellRightJ','ShellLeftJ'}:pairs.append((key,other))
rr=check_pairs(sh,pairs,workers=3);raw=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,rr)];hits=[q for q in raw if q['volume']>.01];r={'ready':not hits,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'press_mm':.4,'tool_diameter_mm':1.3,'hits':hits,'pair_volumes':raw};(O/'v7_switch_entry.json').write_text(json.dumps(r,indent=2));print('ENTRY',r['ready'],'HITS',hits,flush=True)
