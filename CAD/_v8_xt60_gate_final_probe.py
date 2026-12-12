import os,sys,json
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R),str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
import _v8_xt60_gate_design as helper
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/diagnostic_014512/Ball_v8_failed_recompute.FCStd'));p=bg.P(d.Params)
base=Part.Shape();base.read(str(R/'screwfree_v8/diagnostic_014512/prospective_cnc_switch_frame.brep'))
parts=['BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','GSwitchA','GSwitchB','GCoins','ShellRightJ','ShellLeftJ']
stock={n:d.getObject(n).Shape.copy()for n in parts};oldz=float(d.Params.xt60_z);old_body,old_cuts,old_hook=bg.xt60_cradle(p);old_hardware=bg.xt60_model(p)
r={'old_xt60_z':oldz,'variants':[]}
for z in(oldz,-54.5):
 d.Params.xt60_z=z
 frame=base.copy()
 body,cuts,hook=bg.xt60_cradle(p)
 if z!=oldz:
  frame=frame.cut(bg.sf_safe_union([old_body,old_hook])).fuse(body).cut(cuts).cut(bg.xt60_tail_clearance(p)).fuse(hook)
  corridor=bg.box(2.5,18.,bg.bay_geom(p)['yo0']-p.xt60_width-.2,bg.bay_geom(p)['yo0']+.3,z-4,z+3.5)
  frame=frame.cut(corridor).fuse(body.cut(cuts).cut(bg.xt60_tail_clearance(p))).fuse(hook)
  xtshape=bg.xt60_model(p);bb=xtshape.BoundBox;cup=xtshape.common(bg.box(-100,100,-100,100,z+.05,z+12)).BoundBox
  frame=frame.cut(bg.box(bb.XMin-.3,bb.XMax+.3,-100,bb.YMax+.4,bb.ZMin-.3,z+.2))
  frame=frame.cut(bg.box(cup.XMin-.3,cup.XMax+.3,-100,cup.YMax+.4,z-.1,bb.ZMax+.3))
 gate=bg._xt60_centered(p,helper.gate(bg.xt60_geom(p),p));xt=bg.xt60_model(p)
 sh={'frame':frame,'gate':gate,'XT60':xt,**stock};pairs=[('gate',n)for n in sh if n!='gate']+[('XT60','frame')]
 rows=check_pairs(sh,pairs,workers=3);item={'z':z,'topology':{'frame_valid':frame.isValid(),'frame_solids':len(frame.Solids),'gate_valid':gate.isValid(),'gate_solids':len(gate.Solids)},'gate_bounds':str(gate.BoundBox),'hardware_bounds':str(xt.BoundBox),'nominal':[{'pair':pair,'volume':row.volume,'bounds':row.bounds}for pair,row in zip(pairs,rows)]};r['variants'].append(item)
 print('VARIANT',z,item,flush=True)
 if z!=oldz:
  translated=old_hardware.copy();translated.translate(App.Vector(0,0,z-oldz));item['stock_shape_symmetric_difference']=xt.cut(translated).Volume+translated.cut(xt).Volume
  frame.exportBrep(str(O/'lowered_frame.brep'));gate.exportBrep(str(O/'lowered_gate.brep'))
  item['stock_insertion']=[]
  for slide in(0,.5,1,2,4,8,16,32,60):
   shape=xt.copy();shape.translate(App.Vector(0,-slide,0));rr=check_pairs({'xt':shape,'frame':frame},[('xt','frame')],workers=1);item['stock_insertion'].append({'slide_y':slide,'volume':rr[0].volume,'bounds':rr[0].bounds})
  item['side_motor_restraint']=[]
  for side in('R','L'):
   for axis in range(3):
    for sign in(-1,1):
     delta=[0,0,0];delta[axis]=sign*.5;shape=stock['SideMotor'+side].copy();shape.translate(App.Vector(*delta));rr=check_pairs({'motor':shape,'frame':frame,'lid':stock['GArmLid'+side]},[('motor','frame'),('motor','lid')],workers=2);item['side_motor_restraint'].append({'motor':side,'axis':axis,'sign':sign,'common':sum(row.volume for row in rr)})
  item['capture']=[]
  for axis in range(3):
   for sign in(-1,1):
    delta=[0,0,0];delta[axis]=sign*.5;shape=gate.copy();shape.translate(App.Vector(*delta));rr=check_pairs({'gate':shape,'frame':frame,'XT60':xt},[('gate','frame'),('gate','XT60')],workers=2);item['capture'].append({'axis':axis,'sign':sign,'common':sum(x.volume for x in rr)})
  shape=xt.copy();shape.translate(App.Vector(0,0,-.5));rr=check_pairs({'xt':shape,'gate':gate},[('xt','gate')],workers=1);item['xt60_down_capture']=rr[0].volume
  item['xt60_all_restraint']=[]
  for axis in range(3):
   for sign in(-1,1):
    delta=[0,0,0];delta[axis]=sign*.8;shape=xt.copy();shape.translate(App.Vector(*delta));rr=check_pairs({'xt':shape,'frame':frame,'gate':gate},[('xt','frame'),('xt','gate')],workers=2);item['xt60_all_restraint'].append({'axis':axis,'sign':sign,'common':sum(x.volume for x in rr)})
  item['service']=[]
  for slide in(0,.3,.5,1,2,4,6,8,10):
   raw=helper.gate(bg.xt60_geom(p),p,.3);raw.translate(App.Vector(0,-slide,0));shape=bg._xt60_centered(p,raw);blockers={n:s for n,s in stock.items()if not n.startswith('Shell')};rr=check_pairs({'key':shape,'frame':frame,'XT60':xt,**blockers},[('key',n)for n in ['frame','XT60']+list(blockers)],workers=3);item['service'].append({'raw_slide_y':-slide,'lower_z':0,'results':[{'part':pair[1],'volume':row.volume}for pair,row in zip([('key',n)for n in ['frame','XT60']+list(blockers)],rr)]})
  for lower in(2,4,8,16,24,40):
   raw=helper.gate(bg.xt60_geom(p),p,.3);raw.translate(App.Vector(0,-10,-lower));shape=bg._xt60_centered(p,raw);blockers={n:s for n,s in stock.items()if not n.startswith('Shell')};rr=check_pairs({'key':shape,'frame':frame,'XT60':xt,**blockers},[('key',n)for n in ['frame','XT60']+list(blockers)],workers=3);item['service'].append({'raw_slide_y':-10,'lower_z':-lower,'results':[{'part':pair[1],'volume':row.volume}for pair,row in zip([('key',n)for n in ['frame','XT60']+list(blockers)],rr)]})
  item['ready']=item['topology']['frame_valid']and item['topology']['frame_solids']==1 and max(x['volume']for x in item['nominal'])<.001 and all(x['common']>.001 for x in item['capture'])and item['xt60_down_capture']>.001 and all(x['volume']<.001 for row in item['service']for x in row['results'])and all(x['volume']<.001 for x in item['stock_insertion'])and all(x['common']>.001 for x in item['side_motor_restraint']+item['xt60_all_restraint'])
  print('LOWERED_GATE_READY',item['ready'],flush=True)
(O/'v8_xt60_gate_revised_probe.json').write_text(json.dumps(r,indent=2))
