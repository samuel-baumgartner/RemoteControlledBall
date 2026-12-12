"""Stock XT60 +X insertion using its real existing outer-wall cantilever."""
import os,sys,json,hashlib,ast
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v5/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params);g=bg.xt60_geom(p);x0,x1,y0=g['x0'],g['xt'],g['y0'];za,zb=g['zt'],g['zr']-1.5
frame=d.PendulumFrame.Shape.copy();sh={'frame':frame};pairs=[];physical=set()
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
for n in physical-{'GXT60','GXT60Gate','ShellRightJ','ShellLeftJ','PendulumFrame'}:
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);sh[n]=s
blockers=list(sh)
for dist in (0.,.2,.5,1.,2.,3.,5.,8.,12.,20.,40.,60.):
 key='stock-entry-from-below'+str(dist);s=d.GXT60.Shape.copy();s.translate(App.Vector(0,0,-dist));sh[key]=s;pairs.extend((key,n)for n in blockers)
rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':b,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.01];r={'ready':not hits,'model_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'insertion':'stock whole mated assembly enters from-below -Z moving+Z, lower gate off; no hardware or printed-leaf deformation','hits':hits,'pair_volumes':rows};(O/'xt60_stock_entry.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
