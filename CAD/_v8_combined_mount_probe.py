"""Generic proven switchkeeper applied to actual V8 fresh frame and stock switches."""
import os,sys,json,math
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R),str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
from v7_switch_keeper_geometry import functions
cuts,keeper,local_cuts=functions(bg)
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/diagnostic_014512/Ball_v8_failed_recompute.FCStd'));p=bg.P(d.Params)
d.GPCBBridges.Shape=bg.sf_pcb_bridges(p);frame=bg.sf_final_frame(p)
r={'parts':{},'batches':[],'unresolved':[]}
for name,shape in [('frame',frame),('capA',keeper(p,1)),('capB',keeper(p,-1)),('releasedA',keeper(p,1,.6)),('releasedB',keeper(p,-1,.6))]:
 r['parts'][name]={'valid':shape.isValid(),'solids':len(shape.Solids),'volume':shape.Volume};shape.exportBrep(str(O/(name+'.brep')))
 if not shape.isValid()or len(shape.Solids)!=1:r['unresolved'].append({'topology':name})
print('PARTS',r['parts'],flush=True)
def run(label,sh,pairs,positive=False):
 rows=check_pairs(sh,pairs,workers=3);item={'name':label,'positive_required':positive,'results':[{'pair':pair,'volume':row.volume,'bounds':row.bounds}for pair,row in zip(pairs,rows)]};r['batches'].append(item)
 bad=[x for x in item['results']if(x['volume']<=.001 if positive else x['volume']>.001)]
 if bad:r['unresolved'].append({'batch':label,'bad':bad})
 print('BATCH',label,'pairs',len(pairs),'bad',bad,flush=True)
physical=['BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','GSwitchA','GSwitchB','GXT60','GCoins','GMainPinionFork']
nominal={'frame':frame,'capA':keeper(p,1),'capB':keeper(p,-1),**{n:d.getObject(n).Shape.copy()for n in physical}}
run('nominal',nominal,[(a,b)for a in('frame','capA','capB')for b in physical if a!=b]+[('capA','frame'),('capB','frame')])
for sign,name,cap in[(1,'GSwitchA','capA'),(-1,'GSwitchB','capB')]:
 for distance in(0,.2,.5,1,2,3,4,8,16,32):
  shape=nominal[name].copy();shape.translate(App.Vector(0,distance,0));run('unpressed_switch_entry_'+name+str(distance),{'switch':shape,'frame':frame},[('switch','frame')])
 for part in(name,cap):
  for axis in range(3):
   for direction in(-1,1):
    delta=[0,0,0];delta[axis]=direction*.8;shape=nominal[part].copy();shape.translate(App.Vector(*delta));other=cap if part==name else name;run('capture_'+part+str(axis)+str(direction),{'part':shape,'frame':frame,'other':nominal[other]},[('part','frame'),('part','other')],False)
    rows=r['batches'][-1]['results'];r['unresolved']=[x for x in r['unresolved']if x.get('batch')!=r['batches'][-1]['name']]
    if sum(x['volume']for x in rows)<.001:r['unresolved'].append({'unretained':part,'axis':axis,'sign':direction})
 for distance in(0,.2,.5,1,2,4,8,16,32):
  shape=keeper(p,sign,.6);shape.translate(App.Vector(0,distance,0));blockers={n:nominal[n]for n in physical if not n.startswith('GBoard_')};run('keeper_released_entry_'+cap+str(distance),{'key':shape,'frame':frame,**blockers},[('key',n)for n in ['frame']+list(blockers)])
 U,vh,wh=bg.head_dims(p);point=App.Placement(bg.stop_matrix(p,sign)).multVec(App.Vector(-U-.6,0,-12));direction=App.Vector(-sign,0,-.1);tool=Part.makeCylinder(.65,30,point,direction)
 blockers={n:nominal[n]for n in physical if not n.startswith('GBoard_')};run('release_tool_'+cap,{'tool':tool,'frame':frame,**blockers},[('tool',n)for n in ['frame']+list(blockers)])
# Full-width replacement PCB roots must survive both CNC/switch channels.
rr=check_pairs({'bridge':bg.sf_pcb_bridges(p),'frame':frame},[('bridge','frame')],workers=1)
r['pcb_bridge_missing']=bg.sf_pcb_bridges(p).Volume-rr[0].volume
if r['pcb_bridge_missing']>.001:r['unresolved'].append({'missing_new_pcb_bridge':r['pcb_bridge_missing']})
# Actual CNC retaining face and its released insertion route.
b=bg.board(p,'cnc');rot=bg.rot(b['th']).Rotation
for axis in range(3):
 for sign in(-1,1):
  delta=[0,0,0];delta[axis]=sign*.8;shape=d.GBoard_cnc.Shape.copy();shape.translate(rot.multVec(App.Vector(*delta)));rows=check_pairs({'board':shape,'frame':frame},[('board','frame')],workers=1)
  r.setdefault('cnc_capture',[]).append({'axis':axis,'sign':sign,'common':rows[0].volume})
  if rows[0].volume<.001:r['unresolved'].append({'unretained_cnc':axis,'sign':sign})
released_frame=frame.cut(bg.sf_cnc_latch_slot(p)).fuse(bg.sf_cnc_latch(p,1.4))
if not released_frame.isValid()or len(released_frame.Solids)!=1:r['unresolved'].append({'released_cnc_frame_disconnected':True})
for distance in(0,.3,1,2,4,8,16,32,64,80):
 shape=d.GBoard_cnc.Shape.copy();shape.translate(App.Vector(-distance,0,0));run('cnc_released_entry_'+str(distance),{'board':shape,'frame':released_frame},[('board','frame')])
# Real1.3mm support picks fit both1.6mm beam gaps, open from above the frame.
u0=bg.ends(b)[0];n0,n1=bg.pcb_n(p,b)
for x in(u0-3.,u0-p.board_fit+.8):
 for y in(21.8,23.7):
  tool=Part.makeCylinder(.65,frame.BoundBox.ZMax+5-(n0-14.3),App.Vector(x,y,frame.BoundBox.ZMax+5),App.Vector(0,0,-1));run('cnc_support_pick_'+str(x)+'_'+str(y),{'tool':tool,'frame':frame},[('tool','frame')])
# Coupled side module/lid top insertion remains open with all fixed new roots.
for side in('R','L'):
 for distance in(0,4,12,24,35,48,60,80):
  shapes={'frame':frame,'capA':nominal['capA'],'capB':nominal['capB']}
  for name in('SideMotor'+side,'GArmPinion'+side,'GArmLid'+side):shapes[name]=d.getObject(name).Shape.copy();shapes[name].translate(App.Vector(0,0,distance))
  run('side_column_'+side+str(distance),shapes,[(a,b)for a in('SideMotor'+side,'GArmPinion'+side,'GArmLid'+side)for b in('frame','capA','capB')])
for name,wire,entry in bg.sf_wire_envelopes(p):run('top_wire_'+name,{'entry':entry,'frame':frame,'capA':nominal['capA'],'capB':nominal['capB']},[('entry',b)for b in('frame','capA','capB')])
sh={'frame':frame,'capA':nominal['capA'],'capB':nominal['capB']};pairs=[]
for angle in range(-90,91,3):
 for part in('BatteryCase','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper','WSMotor','WSGearPrint'):
  key=part+'@'+str(angle);sh[key]=bg.ry(d.getObject(part).Shape.copy(),angle);pairs.extend((key,b)for b in('frame','capA','capB'))
run('dense_WS',sh,pairs)
r['ready']=not r['unresolved'];(O/'v8_combined_mount_probe.json').write_text(json.dumps(r,indent=2));print('V8_SWITCH_READY',r['ready'],flush=True)
