"""Limited-angle simple-cutter correction of the reproduced V8 sweep-cut failure."""
import os,sys,json,hashlib,zipfile,time
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params)
z=zipfile.ZipFile(R/'screwfree_v8/peer_v8_diagnostics/v8_cut_inconsistency_fixture.zip')
sweep=Part.Shape();sweep.importBrepFromString(z.read('sweep.brep').decode())
base=d.PendulumTrimmed.Shape.copy().cut(sweep)
g=bg.ws_geom(p);margin=.8
body=bg.box(-21.15-margin,21.15+margin,g['y0']-.7,g['yf']+.7,-g['d']-21.15-margin,-g['d']+21.15+margin)
t=time.time()
for angle in range(-90,91,3):
 base=base.cut(bg.ry(body,angle))
 if angle%30==0:print('SIMPLE_CUT',angle,base.Volume,time.time()-t,flush=True)
base=base.cut(bg.sf_main_fork_slots(p)).cut(d.GCableRibs.Shape.copy())
base=base.fuse(bg.cable_ribs(p).cut(sweep))
for sh in(d.GMainLatchHooks.Shape,d.GCapMounts.Shape,bg.sf_main_fork_receiver(p),d.GSidePinionForkR.Shape,d.GSidePinionForkL.Shape,bg.sf_lid_counterfaces(p),bg.sf_pcb_bridges(p)):base=base.fuse(sh.copy())
base=base.cut(bg.switch_keepout(p)).cut(bg.sf_lid_slots(p))
base.exportBrep(str(O/'simple_corrected_frame.brep'))
r={'source_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((R/'tools/parallel_collision.py').read_bytes()).hexdigest(),'frame':{'valid':base.isValid(),'solids':len(base.Solids),'volumes':[s.Volume for s in base.Solids]},'samples':[]}
print('FRAME',r['frame'],flush=True)
sh={'frame':base};pairs=[]
for angle in range(-90,91,3):
 for name in('BatteryCase','WSMotor','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'):
  k=name+'@'+str(angle);sh[k]=bg.ry(d.getObject(name).Shape.copy(),angle);pairs.append((k,'frame'))
rr=check_pairs(sh,pairs,workers=3)
for pair,row in zip(pairs,rr):
 if row.volume>.001:print('REMAINING',pair,row.volume,row.bounds,flush=True)
 r['samples'].append({'pair':pair,'volume':row.volume,'bounds':row.bounds})
r['ready']=r['frame']['valid']and r['frame']['solids']==1 and all(x['volume']<.001 for x in r['samples'])
(O/'simple_cut_probe.json').write_text(json.dumps(r,indent=2));print('SIMPLE_READY',r['ready'],flush=True)
