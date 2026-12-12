"""Combined exact V7 small-hardware retention, assembly and exposed tools."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_layout as bg
from types import SimpleNamespace
cnc=SimpleNamespace(slot=bg.sf_cnc_slot,leaf=bg.sf_cnc_leaf)
esp=SimpleNamespace(geom=bg.sf_esp_geom,slot=bg.sf_esp_slot,leaf=bg.sf_esp_leaf)
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
cuts=bg.sf_switch_cuts;keeper=bg.sf_switch_keeper;src=R/'revision_layout_v7/candidate/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
physical=set()
for node in ast.parse((R/'_v7_layout.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
sh={n:world(d.getObject(n))for n in physical};base=d.SmallMountFrameCut.Shape.copy();bypass=d.GPCBLeftBypass.Shape.copy();frame=sh['PendulumFrame'];released_cnc=frame.cut(d.GCNCEntryLeaf.Shape).fuse(cnc.leaf(p,1.4));released_esp=frame.cut(d.GESPEntryLeaf.Shape).fuse(esp.leaf(p,.9))
sh['CNCReleasedFrame']=released_cnc;sh['ESPReleasedFrame']=released_esp;sh['CNCBackground']=frame.cut(d.GCNCEntryLeaf.Shape);sh['ESPBackground']=frame.cut(d.GESPEntryLeaf.Shape);sh['CNCLeaf']=d.GCNCEntryLeaf.Shape.copy();sh['ESPLeaf']=d.GESPEntryLeaf.Shape.copy();sh['bypass']=bypass
r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'parts':{},'batches':{},'side_service_prerequisite':['MainMotor','MainGear','GMainFork removed; electronics fitted after side motors'],'notes':['Named fixed-sun split ridge2.8..3.8mm3 is the only nominal contact exception. Printed material/strength/support removal untested.']}
for n in ('PendulumFrame','CNCReleasedFrame','ESPReleasedFrame','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate','bypass'):
 s=sh[n];r['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume};s.exportBrep(str(O/(n+'.brep')))
def batch(label,pairs,positive=False):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,rr)];hits=[]
 for row in rows:
  if positive:
   if row['volume']<=.01:hits.append(row)
  elif row['volume']>.01:
   if label=='static' and set((row['a'],row['b']))=={'PendulumFrame','GArmPlateR'} and 2.8<row['volume']<3.8:continue
   hits.append(row)
 r['batches'][label]={'pairs':len(rows),'hits':hits,'pair_volumes':rows};(O/'layout_small_mounts.json').write_text(json.dumps(r,indent=2));print(label,'HITS',hits,flush=True)
import itertools
batch('static',list(itertools.combinations(sorted(physical),2)))
# Independent six-axis bounds; aggregates retain eachpose result separately.
pairs=[]
for n in ('GSwitchA','GSwitchB','GBoard_cnc','GBoard_steck','GBoard_stepdown','GXT60','Battery','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):
 block='blockers'+n;sh[block]=Part.makeCompound([sh[q]for q in physical-{n}])
 for axis in range(3):
  for sign in (-1,1):
   key='capture'+n+str(axis)+str(sign);s=sh[n].copy();s.translate(App.Vector(*(sign*.5 if i==axis else 0 for i in range(3))));sh[key]=s;pairs.append((key,block))
batch('all_small_hardware_capture',pairs,True)
# Bothboard entry paths with only their actual released leaves; fixedothersremain.
pairs=[]
for n,target,rotation,axis in [('GBoard_cnc','CNCReleasedFrame',App.Rotation(),App.Vector(-1,0,0))]:
 for dist in (0.,.3,1.,2.,4.,8.,16.,32.,64.,80.):
  key='entry'+n+str(dist);s=sh[n].copy();s.translate(rotation.multVec(axis)*dist);sh[key]=s;pairs.append((key,target))
for dz,dy in [(z,0.)for z in(0.,.5,1.,1.5,2.)]+[(2.,v)for v in(0.,.2,.5,1.,2.,4.,8.,16.,32.,60.)]:
 key='entryESP'+str(dz)+'-'+str(dy);s=sh['GBoard_steck'].copy();s.translate(App.Vector(0,-dy,dz));sh[key]=s;pairs.append((key,'ESPReleasedFrame'))
# These electronics fit before external arms, bearings and shells; otherboards
# remain out while each board follows its own released rail.
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GArmKeeperR','GArmKeeperL','GArmSpacerR','GArmSpacerL'}
for key,target in list(pairs):
 for other in physical-external-{'PendulumFrame','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,other))
batch('board_entry',pairs)
# Uncompressed stock switches slide from+Y with their own keeper off;
# released keepers then close the keyed front openings.
pairs=[]
for side,sign in (('A',1),('B',-1)):
 for dist in (0.,.2,.5,1.,2.,3.,5.,10.,20.,35.,60.):
  key='switch-entry'+side+str(dist);s=sh['GSwitch'+side].copy();s.translate(App.Vector(0,dist,0));sh[key]=s
  for n in physical-external-{'GSwitch'+side,'GSwitchKeeper'+side,'GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,n))
 for dist in (0.,.2,.5,1.,2.,3.,5.,10.,20.,35.):
  key='keeper-entry'+side+str(dist);s=bg.sf_switch_keeper(p,sign,.6);s.translate(App.Vector(0,dist,0));sh[key]=s
  for n in physical-external-{'GSwitchKeeper'+side,'GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,n))
batch('stock_switch_and_keeper_entry',pairs)
# Lower gate removal precedes any XT60 unplugging. Its .3mm jaw release,
# raw-Y10mm withdrawal and raw-Z40mm lowering include every installed blocker.
pairs=[]
for dy,dz in [(v,0.)for v in (0.,.2,.5,1.,2.,3.,4.,6.,8.,10.)]+[(10.,v)for v in (0.,.5,1.,2.,5.,10.,20.,40.)]:
 key='XTgate-service'+str(dy)+'-'+str(dz);s=bg.sf_xt60_gate(p,.3);s.translate(App.Vector(0,-dy,-dz));sh[key]=s
 for n in physical-{'GXT60Gate','ShellRightJ','ShellLeftJ'}:pairs.append((key,n))
batch('XTgate_service',pairs)
# Actual shifted connector insertion, gateoff; manufacturer mating halves
# are separated at their modeled mating plane, never inventing a smallerplug.
import v8_existing_mount_release_candidate as retained_release
g=bg.xt60_geom(p);mating=g['zf']-6.5
male=sh['GXT60'].common(bg.box(-100,100,-100,100,mating,100))
female=sh['GXT60'].common(bg.box(-100,100,-100,100,-150,mating))
assert male.isValid()and len(male.Solids)==1 and female.isValid()and len(female.Solids)==1
released_xt=retained_release.xt60(bg,p,frame.copy(),1.)
sh['XTReleasedFrame']=released_xt;sh['XTSeatedMale']=male
r['parts']['XTReleasedFrame']={'valid':released_xt.isValid(),'solids':len(released_xt.Solids),'volume':released_xt.Volume,'volume_delta':released_xt.Volume-frame.Volume}
assert abs(released_xt.Volume-frame.Volume)<.02
pairs=[]
for dz in(0.,.2,.5,1.,2.,4.,8.,16.,32.,64.):
 key='XTmale-entry'+str(dz);sh[key]=male.copy();sh[key].translate(App.Vector(0,0,-dz));pairs.append((key,'XTReleasedFrame'))
 for other in physical-external-{'PendulumFrame','GXT60','GXT60Gate','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,other))
batch('preconnected_XT_male_entry_from_below',pairs)
pairs=[]
for dz in(0.,.2,.5,1.,2.,4.,8.,16.,32.,64.):
 key='XTfemale-entry'+str(dz);sh[key]=female.copy();sh[key].translate(App.Vector(0,0,-dz));pairs.extend(((key,'XTSeatedMale'),(key,'PendulumFrame')))
 for other in physical-external-{'PendulumFrame','GXT60','GXT60Gate','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,other))
batch('XT_circuit_half_entry_from_below',pairs)
# Exposed leaf toolcorridors omit only the contacted named flexibleleaf.
b=bg.board(p,'cnc');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b);pnt=bg.rot(b['th']).multVec(App.Vector(u0-1.35,v1-5.,(n0+n1)/2));sh['CNCTool']=Part.makeCylinder(.5,7.,pnt,bg.rot(b['th']).Rotation.multVec(App.Vector(0,1,0)))
b,uc,hw,v0,v1,n0,n1,web=esp.geom(p);pnt=bg.rot(b['th']).multVec(App.Vector(uc+hw-2.,v1+1.2,(n0+n1)/2));sh['ESPTool']=Part.makeCylinder(.5,4.,pnt,App.Vector(1,0,0))
pairs=[('CNCTool','CNCBackground'),('ESPTool','ESPBackground')]
for key in ('CNCTool','ESPTool'):
 for n in physical-{'PendulumFrame','ShellRightJ','ShellLeftJ','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,n))
for side,sign in (('A',1),('B',-1)):
 U,vh,wh=bg.head_dims(p);point=bg.stop_matrix(p,sign).multVec(App.Vector(-U-.6,0,-12.));key='SWTool'+side;axis=App.Vector(-sign,0,-.1);axis.normalize();sh[key]=Part.makeCylinder(.65,30.,point,axis)
 for n in physical-{'GSwitch'+side,'GSwitchKeeper'+side,'ShellRightJ','ShellLeftJ','GBoard_cnc','GBoard_steck','GBoard_stepdown'}:pairs.append((key,n))
batch('combined_release_tools',pairs)
batch('tools_reach_named_leaves',[('CNCTool','CNCLeaf'),('ESPTool','ESPLeaf')],True)
# Both sides of the integral CNCbeam have1.6mm axial print gaps, open above
# the entire frame for a straight1.3mm support-removal pick.
pairs=[]
b=bg.board(p,'cnc');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b)
for label,x in [('lower',u0-3.),('upper',u0-p.board_fit+.8)]:
 key='cnc-support-pick'+label;s=Part.makeCylinder(.65,n1+28.-(n0-12.5),App.Vector(x,v1+p.board_fit+1.4,n0-12.5),App.Vector(0,0,1));sh[key]=bg.placed(s,b['th']);pairs.append((key,'PendulumFrame'))
batch('cnc_print_support_corridors',pairs)
# Side motors and lids install before the main drive. For service remove
# the main motor, pinion and thrust key first, as required by the guide.
pairs=[]
for side,sign in (('R',1),('L',-1)):
 for lift in (0.,1.,2.,5.,10.,20.,35.,50.,70.,90.):
  for stem in ('SideMotor','GArmLid'):
   key='motorpath'+side+stem+str(lift);s=sh[stem+side].copy()if stem=='SideMotor'else bg.sf_lid_released(p,sign,1.3);s.translate(App.Vector(0,0,lift));sh[key]=s
   for n in ('PendulumFrame','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):pairs.append((key,n))
batch('side_motor_top_columns',pairs)
# Positive side-motor lift capture must survive the main-motor lid notch.
pairs=[]
for side in ('R','L'):
 for lift in (.25,.5,1.,2.):
  key='side_capture'+side+str(lift);s=sh['SideMotor'+side].copy();s.translate(App.Vector(0,0,lift));sh[key]=s;pairs.append((key,'GArmLid'+side))
batch('side_motor_lift_capture',pairs,True)
# Denseactual61WSmoving geometry against everynewstatic keeper and frame.
pairs=[]
for angle in range(-90,91,3):
 for n in ('BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainer0','GCoinRetainer1'):
  key='swing'+str(angle)+n;sh[key]=bg.ry(sh[n],angle)
  for other in ('PendulumFrame','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):pairs.append((key,other))
batch('dense_WS',pairs)
r['input_file_unchanged']=hashlib.sha256(src.read_bytes()).hexdigest()==r['input_sha256'];r['checker_sha256']=hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest();r['generator_sha256']=bg._GENERATOR_REVISION
r['ready']=r['input_file_unchanged'] and r['checker_sha256']=='d6f6ffb539641bc32e28957cdc54276501c0498e729918cb5d6dc352cd706b15' and all(v['valid']and v['solids']==1 for v in r['parts'].values())and all(not v['hits']for v in r['batches'].values());(O/'layout_small_mounts.json').write_text(json.dumps(r,indent=2));print('COMBINED READY',r['ready'],flush=True)
