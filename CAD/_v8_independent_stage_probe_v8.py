"""V8 peer's read-only V8 sweep/construction-stage localization."""
import os,sys,json,hashlib,time
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
r={'source_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'motion':{n:str(getattr(d.Motion,n))for n in ['swing','chassis_angle']},'coverage':[],'stages':[]};(O/'v8_peer_stages.json').write_text(json.dumps(r,indent=2))
sweep=bg.arm_sweep(p);print('PEER_SWEEP',sweep.Volume,sweep.isValid(),len(sweep.Solids),flush=True)
neutral=world(d.WSMotor);simple=bg.motor_model0(p)
print('NEUTRAL_MATCH',neutral.Volume,simple.Volume,neutral.cut(simple).Volume,'placements',d.WSMotor.Placement,d.WSMotor.getGlobalPlacement(),flush=True)
ss={'sweep':sweep,'simple':simple,'neutralactual':neutral};pairs=[]
for a in [-90,0,90]:
 key='motor'+str(a);ss[key]=bg.ry(neutral,a);pairs.append((key,'sweep'));r['coverage'].append({'angle':a,'actual_volume':ss[key].Volume,'raw_missing_from_sweep':ss[key].cut(sweep).Volume})
rows=check_pairs(ss,pairs,workers=2)
for item,row in zip(r['coverage'],rows):item['checker_common']=row.volume;item['checker_missing']=item['actual_volume']-row.volume
print('COVERAGE',r['coverage'],flush=True)
stages={};base=world(d.PendulumTrimmed);stages['01_base_minus_sweep']=base.cut(sweep.copy());stages['02_main_slots']=stages['01_base_minus_sweep'].cut(bg.sf_main_fork_slots(p));stages['03_replace_cableribs']=stages['02_main_slots'].cut(world(d.GCableRibs)).fuse(bg.cable_ribs(p).cut(sweep.copy()))
adds=[('GMainLatchHooks',world(d.GMainLatchHooks)),('GCapMounts',world(d.GCapMounts)),('receiver',bg.sf_main_fork_receiver(p)),('SideForkR',world(d.GSidePinionForkR)),('SideForkL',world(d.GSidePinionForkL)),('LidCounterfaces',bg.sf_lid_counterfaces(p)),('PCBBridges',bg.sf_pcb_bridges(p))]
sh=stages['03_replace_cableribs'];n=4
for name,addition in adds:
 sh=sh.fuse(addition.copy());stages[str(n).zfill(2)+'_add_'+name]=sh.copy();n+=1;ss['addition '+name]=addition
stages['11_switch_lid_cuts']=sh.cut(bg.switch_keepout(p)).cut(bg.sf_lid_slots(p));ss.update(stages)
pairs=[(key,'motor'+str(angle))for key in stages for angle in[-90,0,90]]+[(key,'motor'+str(angle))for key in ss if key.startswith('addition ')for angle in[-90,90]]
for pair,row in zip(pairs,check_pairs(ss,pairs,workers=2)):
 r['stages'].append({'pair':pair,'volume_mm3':row.volume,'bounds':row.bounds});print('STAGE',pair,row.volume,row.bounds,flush=True)
(O/'v8_peer_stages.json').write_text(json.dumps(r,indent=2))
