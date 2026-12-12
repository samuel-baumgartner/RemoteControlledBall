"""Focused actual switch-actuation relocation probe; no whole-frame rebuild."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v3/Ball_v7.FCStd';d=App.openDocument(str(src));P=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
neutral={n:world(d.getObject(n)) for n in ('BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainer0','GCoinRetainer1')};r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'source_sha256':bg._GENERATOR_REVISION,'checker_sha256':hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest(),'layouts':[]};assert r['checker_sha256']=='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15'
for z in (-27.,):
 d.Params.ws_switch_z=z;p=bg.P(d.Params);sh={};pairs=[]
 for side,sign in (('A',1),('B',-1)):
  a,h,xb0,xb1,wb=bg.switch_dims(p);plunger=bg._placed(Part.makeCylinder(float(p.switch_plunger_diameter)/2,float(p.switch_plunger_height),App.Vector(xb1-.01,0,0),App.Vector(1,0,0)),bg.stop_matrix(p,sign));switch=bg.switch_model(p,sign);sh[side+'plunger']=plunger;sh[side+'body']=switch.cut(plunger);sh[side+'head']=bg._placed(bg.switch_head_local(p,p.ws_switch_y-(p.ws_motor_y0-.3)),bg.stop_matrix(p,sign));sh[side+'full']=switch
 for angle in range(-90,91,3):
  for n,s in neutral.items():
   key=str(angle)+n;sh[key]=bg.ry(s,angle)
   for side in ('A','B'):
    if angle==(90 if side=='A' else -90) and n=='BatteryCase':pairs.extend(((key,side+'plunger'),(key,side+'body')))
    else:pairs.append((key,side+'full'))
    pairs.append((key,side+'head'))
 rr=check_pairs(sh,pairs,workers=3);raw=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,rr)];expected=[row for row in raw if row['b'].endswith('plunger')];hits=[row for row in raw if row['volume']>.01 and not row['b'].endswith('plunger')];row={'switch_z':z,'expected':expected,'unexpected':hits,'pair_volumes':raw,'ready':all(3.<q['volume']<3.7 for q in expected) and not hits};r['layouts'].append(row);(O/'v7_stop_probe.json').write_text(json.dumps(r,indent=2));print('STOP',z,'expected',expected,'unexpected',len(hits),flush=True)
r['ready']=any(q['ready'] for q in r['layouts']);(O/'v7_stop_probe.json').write_text(json.dumps(r,indent=2))
