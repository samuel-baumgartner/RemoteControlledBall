import os,sys,json
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout
import ballgen7_integral as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
D=A.openDocument(str(R/'Ball_v7.FCStd'));p=b.P(D.Params);frame=D.PendulumFrame.Shape.copy();xt=D.GXT60.Shape.copy();new=b.integral_xt_on_frame(frame,p);sh={'frame':new,'xt':xt};r={'ready':False,'dims':b.integral_xt_dimensions(p),'states':{},'rows':{}}
for rel in(0.,.4,.8,1.2,1.8):
 q=b.integral_xt_on_frame(frame,p,rel);sh['released'+str(rel)]=q;r['states'][str(rel)]={'valid':q.isValid(),'solids':len(q.Solids),'volume':q.Volume,'delta':q.Volume-new.Volume}
pairs=[]
for dist in(0.,.2,.5,1.,2.,3.,5.,10.,20.,30.,50.,70.):
 n='entry'+str(dist);q=xt.copy();q.translate(A.Vector(0,0,-dist));sh[n]=q;pairs.append((n,'released1.8'))
for i in range(3):
 for sg in(-1,1):
  n='capture'+str(i)+str(sg);q=xt.copy();q.translate(A.Vector(*(sg*.5 if j==i else 0 for j in range(3))));sh[n]=q;pairs.append((n,'frame'))
rows=check_pairs(sh,pairs,workers=2);r['rows']=[{'a':a,'b':c,'volume':v.volume}for(a,c),v in zip(pairs,rows)]
for n in('frame','released1.8','xt'):sh[n].exportBrep(str(O/(n+'.brep')))
(O/'probe.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
