import os,sys,json
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_simple as bg
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'revision_simple_v8/candidate/Ball_v8.FCStd'));p=bg.P(d.Params);he=bg.holder_end(p)
parts=[]
for angle in bg.CAP_MOUNT_ANGLES:parts.append(bg.rx(bg.sf_safe_union([bg.box(he+1.2,he+2.2,46.7,51.5,-3.8,3.8),bg.box(he-7.95,he-7.7,50.2,51.5,-3.8,3.8)]),angle))
ext=bg.sf_safe_union(parts);extension=bg.sf_safe_union([ext,bg._mx(ext,-1)])
frame=d.PendulumFrame.Shape.copy().cut(bg.simple_cap_window_tools(p)).fuse(extension)
out={'frame':{'valid':frame.isValid(),'solids':len(frame.Solids),'volume':frame.Volume},'rows':[]};sh={'frame':frame};pairs=[]
def cap_released(side,release):
 sg=1 if side=='R'else-1;whole=d.getObject('Cap'+side).Shape.copy()
 if sg<0:whole=whole.mirror(V(),V(1,0,0))
 root=he+2.6;fixed=whole;pieces=[]
 for angle in bg.CAP_MOUNT_ANGLES:
  tool=bg.rx(bg.box(he-10.1,root,50.,55.,-4.2,4.2),angle);leaf=whole.common(tool);fixed=fixed.cut(tool);leaf=bg.rx(leaf,-angle)
  if release:
   m=A.Matrix();m.A21=-release/12.4;m.A24=release*root/12.4;leaf=leaf.transformGeometry(m)
  pieces.append(bg.rx(leaf,angle))
 q=fixed
 for leaf in pieces:q=q.fuse(leaf)
 return q if sg>0 else q.mirror(V(),V(1,0,0))
for side,sg in [('R',1),('L',-1)]:
 for dist in(0.,.2,.5,1.,2.,5.,10.,20.):
  key=side+str(dist);q=cap_released(side,1.4);q.translate(V(sg*dist,0,0));sh[key]=q;pairs.append((key,'frame'))
 q=d.getObject('Cap'+side).Shape.copy();sh['neutral'+side]=q;pairs.append(('neutral'+side,'frame'))
 for dist in(.3,.7,-.4):
  key='capture'+side+str(dist);q=d.getObject('Cap'+side).Shape.copy();q.translate(V(sg*dist,0,0));sh[key]=q;pairs.append((key,'frame'))
r=check_pairs(sh,pairs,workers=4);out['rows']=[{'a':a,'volume':v.volume,'bounds':v.bounds}for(a,b),v in zip(pairs,r)];out['ready']=out['frame']['valid']and out['frame']['solids']==1 and all(v['volume']<.001 for v in out['rows']if not v['a'].startswith('capture'))and all(v['volume']>.02 for v in out['rows']if v['a'].startswith('capture'))
(O/'cap_window_probe.json').write_text(json.dumps(out,indent=2));print('CAP_WINDOW',out['ready'],flush=True)
