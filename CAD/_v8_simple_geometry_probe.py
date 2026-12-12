import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
import ballgen8_screwfree as old
import ballgen8_simple as bg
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
removed={n for n in physical if n.startswith(('GWinderKeeper','GCapKey'))}
fixed={n:s for n,s in ss.items()if n not in removed and n not in ('PendulumFrame','CapR','CapL')}
# Full frame source dependencies retained; probe replaced frame subfeatures first.
for name,fn in [('mounts',bg.simple_cap_mounts),('capTabsR',lambda p:bg.simple_cap_tabs(p,1)),('winders',lambda p:bg.sf_safe_union(bg.simple_winder_parts(p))),('trough',bg.simple_balance_trough),('cover',bg.simple_balance_cover),('coins',bg.simple_balance_coins)]:
 q=fn(p);out['topology'][name]={'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume};ss[name]=q;q.exportBrep(str(O/(name+'.brep')))
 targets=fixed if name not in ('mounts','winders')else{n:s for n,s in fixed.items()if n not in ('GArmGearR','GArmGearL')}
 pairs=[(name,n)for n in sorted(targets)];r=check_pairs({name:q,**targets},pairs,workers=3)
 out['checks'][name]=[{'part':b,'volume':v.volume}for(a,b),v in zip(pairs,r)]
 (O/'simple_geometry_probe.json').write_text(json.dumps(out,indent=2))
print('PROBE_DONE',flush=True)
