import os,json,sys,hashlib
from pathlib import Path
import FreeCAD as App
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params)
sweep=bg.arm_sweep(p);print('NEW_SWEEP',sweep.Volume,flush=True)
frame=d.PendulumTrimmed.Shape.copy().cut(sweep).cut(bg.sf_main_fork_slots(p))
frame=frame.cut(d.GCableRibs.Shape.copy());frame=frame.fuse(bg.cable_ribs(p).cut(sweep))
receiver=bg.sf_main_fork_receiver(p)
for sh in (d.GMainLatchHooks.Shape,d.GCapMounts.Shape,receiver,d.GSidePinionForkR.Shape,d.GSidePinionForkL.Shape,bg.sf_lid_counterfaces(p),bg.sf_pcb_bridges(p)):frame=frame.fuse(sh.copy())
frame=frame.cut(bg.switch_keepout(p)).cut(bg.sf_lid_slots(p));frame.exportBrep(str(O/'repaired_frame.brep'))
r={'generator_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'frame':{'valid':frame.isValid(),'solids':len(frame.Solids),'pieces':[{'volume':ss.Volume,'bounds':str(ss.BoundBox)}for ss in frame.Solids]},'parts':{},'samples':[]}
print('FRAME',r['frame'],flush=True)
parts={'frame':frame,'key':bg.sf_main_fork(p),'released_key':bg.sf_main_fork(p,.9),'receiver':receiver,'lidR':bg.arm_lid(p,1),'lidL':bg.arm_lid(p,-1),'released_lidR':bg.sf_lid_released(p,1,1.3),'released_lidL':bg.sf_lid_released(p,-1,1.3),'gear':d.MainGear.Shape,'switchA':d.GSwitchA.Shape,'switchB':d.GSwitchB.Shape}
for n,sh in parts.items():r['parts'][n]={'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume}
def test(label,sh,pairs,positive=False):
 rr=check_pairs(sh,pairs,workers=3);row={'label':label,'pairs':pairs,'volumes':[x.volume for x in rr],'positive_required':positive};r['samples'].append(row);print('TEST',label,row['volumes'],flush=True)
test('nominal',parts,[('frame','key'),('frame','lidR'),('frame','lidL'),('frame','switchA'),('frame','switchB'),('key','gear')])
for side in ('R','L'):
 for distance in (0,.5,1,2,5,10,20,40,70):
  sh=parts['released_lid'+side].copy();sh.translate(App.Vector(0,0,distance));test('lid_release_'+side+'_'+str(distance),{'lid':sh,'frame':frame},[('lid','frame')])
 ss=parts['lid'+side].copy();ss.translate(App.Vector(0,0,.5));test('lid_capture_'+side,{'lid':ss,'frame':frame},[('lid','frame')],True)
for distance in (0,.3,1,2,4,8,16,32,64):
 sh=parts['released_key'].copy();sh.translate(App.Vector(0,distance,0));test('main_key_release_'+str(distance),{'key':sh,'frame':frame,'gear':d.MainGear.Shape},[('key','frame'),('key','gear')])
for distance in (-.5,.5,1):
 sh=parts['key'].copy();sh.translate(App.Vector(0,distance,0));test('main_key_capture_'+str(distance),{'key':sh,'frame':frame},[('key','frame')],True)
for side in ('R','L'):
 for distance in (0,4,12,24,35,40,48,60,80):
  sh={'frame':frame}
  for name in ('SideMotor'+side,'GArmPinion'+side):sh[name]=d.getObject(name).Shape.copy();sh[name].translate(App.Vector(0,0,distance))
  test('side_motor_path_'+side+'_'+str(distance),sh,[(n,'frame')for n in sh if n!='frame'])
for name,wire,entry in bg.sf_wire_envelopes(p):test('top_wire_entry_'+name,{'entry':entry,'frame':frame},[('entry','frame')])
for name in ('R','L','Main'):
 for index in (0,1):
  key=bg.sf_winder_keeper(p,name,index)
  test('keeper_nominal_'+name+str(index),{'key':key,'frame':frame},[('key','frame')])
  for lift in(0,.3,.5,1,2,4,6,10):
   key=bg.sf_winder_service(p,name,index,lift)
   test('keeper_overhead_'+name+str(index)+'_'+str(lift),{'key':key,'frame':frame},[('key','frame')])
for angle in(-90,-75,-60,-30,0,30,60,75,90):
 sh={'frame':frame}
 for name in('BatteryCase','WSMotor','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'):sh[name]=bg.ry(d.getObject(name).Shape.copy(),angle)
 test('ws_fixedframe_'+str(angle),sh,[(name,'frame')for name in sh if name!='frame'])

for side in('R','L'):
 for part in('lid','motor'):
  nominal=parts['lid'+side]if part=='lid'else d.getObject('SideMotor'+side).Shape
  for axis in range(3):
   for sign in(-1,1):
    key=nominal.copy();delta=[0,0,0];delta[axis]=sign*.5;key.translate(App.Vector(*delta));block={'frame':frame,'other':d.getObject('SideMotor'+side).Shape if part=='lid'else parts['lid'+side]}
    rr=check_pairs({'part':key,**block},[('part',n)for n in block],workers=2);row={'label':part+'_6dir_'+side+str(axis)+str(sign),'volumes':[sum(x.volume for x in rr)],'positive_required':True};r['samples'].append(row);print(row,flush=True)
 for angle in(-1,1):
  key=d.getObject('SideMotor'+side).Shape.copy();key.rotate(App.Vector(0,p.arm_axis_y,p.arm_axis_z),App.Vector(1,0,0),angle);test('side_stator_torque_'+side+str(angle),{'stator':key,'frame':frame},[('stator','frame')],True)

r['ready']=r['frame']['valid']and r['frame']['solids']==1 and all((all(v>.001 for v in x['volumes'])if x['positive_required']else max(x['volumes'])<.001)for x in r['samples'])
(O/'repair_probe.json').write_text(json.dumps(r,indent=2));print('REPAIR_READY',r['ready'],flush=True)
