import os,sys,json,ast
from pathlib import Path
import FreeCAD as A,Part
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
import ballgen8_screwfree as old,ballgen8_simple as bg
from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'Ball_v8.FCStd'));p=bg.P(d.Params)
contract={}
for node in ast.parse((R/'_v8_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE'):contract[t.id]=set(ast.literal_eval(node.value))
physical=contract['PRINTED']|contract['HARDWARE']
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);return s
ss={n:world(d.getObject(n))for n in physical};out={'topology':{},'checks':{}}
removed={n for n in physical if n.startswith(('GWinderKeeper','GCapKey'))};fixed={n:s for n,s in ss.items()if n not in removed and n not in ('PendulumFrame','CapR','CapL')}
for name,q in [('rail',bg.simple_balance_rail(p)),('pod',bg.simple_balance_pod(p)),('cover',bg.simple_balance_cover(p)),('tabs',bg.simple_cap_tabs(p,1))]:
 out['topology'][name]={'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume};q.exportBrep(str(O/(name+'.brep')))
 pairs=[(name,n)for n in sorted(fixed)];rr=check_pairs({name:q,**fixed},pairs,workers=3)
 out['checks'][name]=[{'part':b,'volume':r.volume}for(a,b),r in zip(pairs,rr)]
 (O/'high_rail_probe.json').write_text(json.dumps(out,indent=2))
# Whole lower interface, keeping new open rail connected to original frame.
base=ss['PendulumFrame'].cut(bg.simple_balance_track_clearance(p));q=base.fuse(bg.simple_balance_rail(p))
out['frame_delta']={'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume,'base_solids':len(base.Solids),'base_volume':base.Volume}
(O/'high_rail_probe.json').write_text(json.dumps(out,indent=2));q.exportBrep(str(O/'frame_rail.brep'))
print('RAIL_PROBE_DONE',out['frame_delta'],flush=True)
