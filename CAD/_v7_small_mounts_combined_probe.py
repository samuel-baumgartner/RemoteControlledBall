"""Combined exact V7 small-hardware retention, assembly and exposed tools."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
import _v7_cnc_latch_design as cnc
import _v7_esp_latch_design as esp
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
from v7_switch_keeper_geometry import functions
import xt60_lower_gate_candidate as xt
cuts,keeper,local=functions(bg);src=R/'validation_v7_screwfree/checkpoint_v4/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
physical=set()
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
sh={n:world(d.getObject(n))for n in physical};cutters=bg.fuse([cuts(p),cnc.slot(p),esp.slot(p)]);base=sh['PendulumFrame'].cut(cutters)
# Bypass the left PCB bridge where the new CNC release slot crosses it.
u0=bg.ends(bg.board(p,'cnc'))[0];xa=u0-p.board_fit+1.8;xb=xa+2.6;bypass=bg.box(xa,xb,16.,18.6,21.,51.4).fuse(bg.box(xa,xb,17.8,25.,49.,51.4))
frame=base.fuse(cnc.leaf(p)).fuse(esp.leaf(p)).fuse(bypass);released_cnc=base.fuse(cnc.leaf(p,1.4)).fuse(esp.leaf(p)).fuse(bypass);released_esp=base.fuse(cnc.leaf(p)).fuse(esp.leaf(p,.9)).fuse(bypass)
sh['PendulumFrame']=frame;sh['CNCReleasedFrame']=released_cnc;sh['ESPReleasedFrame']=released_esp;sh['CNCBackground']=base.fuse(esp.leaf(p)).fuse(bypass);sh['ESPBackground']=base.fuse(cnc.leaf(p)).fuse(bypass);sh['CNCLeaf']=cnc.leaf(p);sh['ESPLeaf']=esp.leaf(p);sh['bypass']=bypass
for side,sign in (('A',1),('B',-1)):sh['GSwitchKeeper'+side]=keeper(p,sign)
sh['GXT60Gate']=xt.gate(bg.xt60_geom(p),p);physical.update(('GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'))
r={'ready':False,'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'parts':{},'batches':{},'notes':['Named fixed-sun split ridge2.8..3.8mm3 is the only nominal contact exception. Printed material/strength/support removal untested.']}
for n in ('PendulumFrame','CNCReleasedFrame','ESPReleasedFrame','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate','bypass'):
 s=sh[n];r['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume};s.exportBrep(str(O/(n+'.brep')))
def batch(label,pairs,positive=False):
 rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,rr)];hits=[]
 for row in rows:
  if positive:
   if row['volume']<=.01:hits.append(row)
  elif row['volume']>.01:
   if label=='static' and set((row['a'],row['b']))=={'PendulumFrame','GArmPlateR'} and 2.8<row['volume']<3.8:continue
   hits.append(row)
 r['batches'][label]={'pairs':len(rows),'hits':hits,'pair_volumes':rows};(O/'combined_small_mounts.json').write_text(json.dumps(r,indent=2));print(label,'HITS',hits,flush=True)
# Actual root volumes into old base and PCB stand, including CNC slot damage.
trim=sorted(d.PendulumTrimmed.Shape.Solids,key=lambda s:s.Volume,reverse=True);sh['oldbase']=trim[0];sh['oldpcb']=trim[1]
batch('bypass_roots',[('bypass','oldbase'),('bypass','oldpcb')],True)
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
for n,target,rotation,axis in [('GBoard_cnc','CNCReleasedFrame',App.Rotation(),App.Vector(-1,0,0)),('GBoard_steck','ESPReleasedFrame',bg.rot(bg.board(p,'steck')['th']).Rotation,App.Vector(0,1,0))]:
 for dist in (0.,.3,1.,2.,4.,8.,16.,32.,64.,80.):
  key='entry'+n+str(dist);s=sh[n].copy();s.translate(rotation.multVec(axis)*dist);sh[key]=s;pairs.append((key,target))
batch('board_entry',pairs)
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
# Both sides of the integral CNCbeam have1.6mm axial print gaps, open above
# the entire frame for a straight1.3mm support-removal pick.
pairs=[]
b=bg.board(p,'cnc');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b)
for label,x in [('lower',u0-3.),('upper',u0-p.board_fit+.8)]:
 key='cnc-support-pick'+label;s=Part.makeCylinder(.65,n1+28.-(n0-12.5),App.Vector(x,v1+p.board_fit+1.4,n0-12.5),App.Vector(0,0,1));sh[key]=bg.placed(s,b['th']);pairs.append((key,'PendulumFrame'))
batch('cnc_print_support_corridors',pairs)
# Existing left/right motor top columns, including released lids and newkeys.
pairs=[]
for side,sign in (('R',1),('L',-1)):
 for lift in (0.,1.,2.,5.,10.,20.,35.,50.,70.,90.):
  for stem in ('SideMotor','GArmLid'):
   key='motorpath'+side+stem+str(lift);s=sh[stem+side].copy()if stem=='SideMotor'else bg.sf_lid_released(p,sign,1.3);s.translate(App.Vector(0,0,lift));sh[key]=s
   for n in ('PendulumFrame','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):pairs.append((key,n))
batch('side_motor_top_columns',pairs)
# Denseactual61WSmoving geometry against everynewstatic keeper and frame.
pairs=[]
for angle in range(-90,91,3):
 for n in ('BatteryCase','GCoins','WSMotor','WSGearPrint','GCoinRetainer0','GCoinRetainer1'):
  key='swing'+str(angle)+n;sh[key]=bg.ry(sh[n],angle)
  for other in ('PendulumFrame','GSwitchKeeperA','GSwitchKeeperB','GXT60Gate'):pairs.append((key,other))
batch('dense_WS',pairs)
r['ready']=all(v['valid']and v['solids']==1 for v in r['parts'].values())and all(not v['hits']for v in r['batches'].values());(O/'combined_small_mounts.json').write_text(json.dumps(r,indent=2));print('COMBINED READY',r['ready'],flush=True)
