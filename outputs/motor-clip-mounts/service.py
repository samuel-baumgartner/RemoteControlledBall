from release_geometry import *
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
from sweeps import motor_sweep
sys.path.insert(0,str(ROOT.parents[1]/'CAD/generator'))
import ballgen9_integral as gen
D=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'));P=gen.P(D.Params)
def sweep(s,v):
 parts=[s]
 for f in s.Faces:
  q=f.extrude(v)
  if abs(q.Volume)>1e-7:
   if q.Volume<0:q.reverse()
   parts.append(q)
 return Part.makeCompound(parts)
S={};pairs=[];r={'passed':False}
try:
 frame=released_main(D);frame.exportBrep(str(ROOT/'MainMotor-released-frame.brep'))
 S['released-frame']=frame
 for n in MOTORS+['BatteryCase','GArmLidR','GArmLidL','PendulumFrame']:
  S[n]=world(D.getObject(n))
 S['main-sweep']=motor_sweep(D,'MainMotor',systems(D)['MainMotor'].Rotation.multVec(V(0,0,80)))
 for n in ['released-frame','BatteryCase','SideMotorR','SideMotorL','GArmLidR','GArmLidL','WSMotor']:pairs.append(('main-sweep',n))
 result=check_pairs(S,pairs,workers=6,pair_timeout=120)
 r['main_continuous_sweep_collisions']=[dict(pair=p,mm3=v.volume) for p,v in zip(pairs,result) if v.volume>1e-5]
 pairs=[]
 # Bottom loading avoids the original overhead frame obstruction.
 S['side-released-frame']=released_sides(D)
 S['side-released-frame'].exportBrep(str(ROOT/'SideMotors-released-frame.brep'))
 for m in ['SideMotorR','SideMotorL']:
  S[m+'-down-sweep']=motor_sweep(D,m,V(0,0,-90))
  for n in ['side-released-frame','BatteryCase','MainMotor','WSMotor','GArmLidR','GArmLidL']:
   pairs.append((m+'-down-sweep',n))
 result=check_pairs(S,pairs,workers=6,pair_timeout=120)
 r['side_continuous_sweep_collisions']=[dict(pair=p,mm3=v.volume) for p,v in zip(pairs,result) if v.volume>1e-5]
 pairs=[]
 # Extract actual saved WS leaf volumes, bend them in-place about fixed front roots.
 neutral=gen.integral_ws_top_latches(P,0).common(S['BatteryCase'])
 bent=bend(neutral,1,55.5,18,2,3.2)
 flex=neutral.common(box(-25,25,0,55.4,-25,15))
 released=S['BatteryCase'].cut(flex).fuse(bent).removeSplitter()
 r['WS_released_topology']=[released.isValid(),len(released.Solids)]
 assert released.isValid() and len(released.Solids)==1
 released.exportBrep(str(ROOT/'WSMotor-released-cradle.brep'))
 S['released-cradle']=released;S['WS-sweep']=motor_sweep(D,'WSMotor',V(0,-90,0));pairs.append(('WS-sweep','released-cradle'))
 result=check_pairs(S,pairs,workers=6,pair_timeout=120)
 r['collisions']=[dict(pair=p,mm3=v.volume) for p,v in zip(pairs,result) if v.volume>1e-5]
 r['passed']=not r['collisions'] and not r['main_continuous_sweep_collisions'] and not r['side_continuous_sweep_collisions']
except Exception:
 import traceback;r['exception']=traceback.format_exc()
(ROOT/'service.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2),flush=True)
