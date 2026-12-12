"""Targeted realSuninsertion relief and robust analytical side-hub profiles."""
import os,sys,json,math
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(R/'validation_v7_screwfree/checkpoint_v2/Ball_v7.FCStd'));p=bg.P(d.Params);g=bg.ws_geom(p);ag=bg.arm_gear_geom(p)
sh={n:d.getObject(n).Shape.copy() for n in ('BatteryCase','GArmPlateR','WSGearPrint','WSMotor','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL')}
oldfork=bg.sf_ws_fork(p);radius=p.ws_module*(p.ws_sun_teeth/2+1)+.3;relief=Part.makeCylinder(radius,30.,App.Vector(0,g['yf']-1,0),App.Vector(0,1,0));sh['fork']=oldfork.cut(relief)
sh['case']=bg._sf_arm_outer_base(p).fuse(sh['fork']).cut(bg.case_cavity(p)).fuse(bg.case_snap(p))
r={'ready':False,'sun_tip_relief_radius':radius,'parts':{},'checks':{},'hits':[]};pairs=[]
for side,sign in (('R',1),('L',-1)):
 xg=ag['xg0'];back=ag['face']+2.7;neck0=xg-2.5;flare0=neck0-2.5
 pts=[(back,0),(back,7.),(flare0,7.),(neck0,4.5),(xg+.01,4.5),(xg+.01,0)]
 wire=Part.makePolygon([App.Vector(sign*x,r0,0) for x,r0 in pts]+[App.Vector(sign*pts[0][0],0,0)])
 hub=Part.Face(wire).revolve(App.Vector(),App.Vector(sign,0,0),360);hub.translate(App.Vector(0,ag['y'],ag['z']))
 if hub.Volume<0:hub.reverse()
 teeth=bg._x_gear(ag['zp'],ag['m'],p.arm_pinion_phase,xg,ag['xg1']-xg,p.gear_backlash/4);teeth.translate(App.Vector(0,ag['y'],ag['z']));teeth=bg._mx(teeth,sign)
 bore=bg.d_bore(p,App.Vector(back-.3,ag['y'],ag['z']),(1,0,0),ag['xg1']-back+.6,ag['face']);bore=bg._mx(bore,sign)
 sh['pinion'+side]=teeth.fuse(hub).cut(bore);pairs.append(('pinion'+side,'GArmPinion'+side))
for name in ('case','fork','pinionR','pinionL'):
 s=sh[name];s.exportBrep(str(O/(name+'.brep')));r['parts'][name]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume,'bounds':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax]}
pairs += [('case','BatteryCase')];rr=check_pairs(sh,pairs,workers=3);r['checks']['equivalence']=[{'a':a,'b':b,'common':v.volume,'a_volume':sh[a].Volume,'b_volume':sh[b].Volume,'symmetric_difference':sh[a].Volume+sh[b].Volume-2*v.volume} for (a,b),v in zip(pairs,rr)]
# Sun remains absent untilcradleinstalled; allphysicalteeth must passfork.
pairs=[]
for dist in (0.,.5,1.,2.,3.,5.,8.,10.,20.):
 key='sun-entry'+str(dist);s=sh['GArmPlateR'].copy();s.translate(App.Vector(0,dist,0));sh[key]=s;pairs.append((key,'case'))
rr=check_pairs(sh,pairs,workers=3);r['checks']['sun_entry']=[{'a':a,'volume':v.volume} for (a,b),v in zip(pairs,rr)];r['hits'] +=[{'a':a,'b':b,'volume':v.volume} for (a,b),v in zip(pairs,rr) if v.volume>.01]
# Verifybothsidepinions96poses, including oldbadmirrored90deg+withdraw.
pairs=[]
for side,sign in (('R',1),('L',-1)):
 for angle in range(0,360,15):
  for dist in (-1.,.5):
   key='capture'+side+str(angle)+'-'+str(dist);s=sh['pinion'+side].copy();s.rotate(App.Vector(0,ag['y'],ag['z']),App.Vector(sign,0,0),angle);s.translate(App.Vector(sign*dist,0,0));sh[key]=s;pairs.append((key,'GArmLid'+side))
rr=check_pairs(sh,pairs,workers=3);r['checks']['side_capture']=[{'a':a,'volume':v.volume} for (a,b),v in zip(pairs,rr)]
pairs=[]
for angle in range(0,360,15):
 for dist in (-1.,1.):
  key='wscap'+str(angle)+'-'+str(dist);s=sh['WSGearPrint'].copy();s.rotate(App.Vector(0,0,-g['d']),App.Vector(0,1,0),angle);s.translate(App.Vector(0,dist,0));sh[key]=s;pairs.append((key,'fork'))
rr=check_pairs(sh,pairs,workers=3);r['checks']['ws_capture']=[{'a':a,'volume':v.volume} for (a,b),v in zip(pairs,rr)]
# Seatedstocksteel must remainclear.
rr=check_pairs(sh,[('case','WSMotor'),('fork','WSGearPrint')],workers=2);r['checks']['seated']=[v.volume for v in rr]
r['ready']=all(v['valid'] and v['solids']==1 for v in r['parts'].values()) and not r['hits'] and all(v['volume']>.05 for k in ('side_capture','ws_capture') for v in r['checks'][k]) and all(v<.01 for v in r['checks']['seated']) and all(abs(v['symmetric_difference'])<.001 and v['common']>0 for v in r['checks']['equivalence'] if v['a'].startswith('pinion')) and abs(r['checks']['equivalence'][-1]['common']-sh['case'].Volume)<.001
(O/'sun_profile_probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
