"""Read-only full winding-band check against actual savedclock90hardware."""
import os,sys,json,ast
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'revision_layout_v7/diagnostic_clock90/failed_diagnostic.FCStd'));p=b.P(d.Params);physical=set()
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
sh={n:world(n)for n in physical-{'PendulumFrame'}};sh['ESPHeaderHousings']=b.esp_free(p);sh['ESPCatchReleased']=b.sf_esp_leaf(p,.9)
def loop(x,z):
 rr=p.winder_radius+p.wire_diameter/2+.25;ya,yb=-64.,-54.
 ed=[Part.makeLine(V(x+rr,ya,z),V(x+rr,yb,z)),Part.Arc(V(x+rr,yb,z),V(x,yb+rr,z),V(x-rr,yb,z)).toShape(),Part.makeLine(V(x-rr,yb,z),V(x-rr,ya,z)),Part.Arc(V(x-rr,ya,z),V(x,ya-rr,z),V(x+rr,ya,z)).toShape()]
 path=Part.Wire(ed);profile=Part.Wire([Part.makeCircle(p.wire_diameter/2,V(x+rr,ya,z),V(0,1,0))]);return path.makePipeShell([profile],True,False)
pairs=[];candidates={}
for delta in(44.,46.):
 x=p.main_motor_front_x-delta;name='coil'+str(delta);sh[name]=b.winder(p,'y',V(x,-59,0),10.,41.,59.);candidates[name]={'x':x,'wire_heights_mm':[44.75,46.5,48.5,50.5,52.5,55.45]}
 for other in sh.copy():
  if other in physical-{'PendulumFrame'}or other in('ESPHeaderHousings','ESPCatchReleased'):pairs.append((name,other))
 for z in candidates[name]['wire_heights_mm']:
  key=name+'wire'+str(z);sh[key]=loop(x,z)
  for other in physical-{'PendulumFrame'}|{'ESPHeaderHousings','ESPCatchReleased'}:pairs.append((key,other))
values=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,values)]
r={'diagnostic_only':True,'candidates':candidates,'pairs':rows,'hits':[q for q in rows if q['volume']>.01]};(O/'coil_wire_band.json').write_text(json.dumps(r,indent=2));print('COILBAND',r['hits'],flush=True)
