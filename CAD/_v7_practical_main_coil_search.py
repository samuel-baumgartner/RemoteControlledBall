"""Full smooth main spool: real shell, stock entries, three usable turns."""
import os,sys,json,math,itertools
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;d=A.openDocument(str(R/'revision_practical_v7/candidate/Ball_v7.FCStd'));p=b.P(d.Params)
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
stocks=('ShellRightJ','ShellLeftJ','SideMotorR','SideMotorL','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','CapR','CapL','GArmLidR','GArmLidL');sh={n:world(n)for n in stocks};axis=A.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-1,0))
for dist in(0.,.25,.5,1.,2.,3.,4.,5.,8.,12.,20.,35.,60.,90.):
 key='main_entry'+str(dist);sh[key]=Part.makeCompound([world('MainMotor'),world('MainGear')]);sh[key].translate(axis*dist)
for dz,dy in((0.,0.),(2.,0.),(2.,.5),(2.,1.),(2.,2.),(2.,4.),(2.,8.),(2.,16.),(2.,32.),(2.,64.)):
 key='ESP_entry'+str(dz)+str(dy);sh[key]=world('GBoard_steck');sh[key].translate(V(0,-dy,dz))
rows=[];pairs=[];names=[n for n in sh]
for x,y,top in itertools.product((-33.,-35.,-37.),(-51.,-49.,-47.),(59.,60.)):
 key='coil'+str(len(rows));q=b.winder(p,'y',V(x,y,0),10.,41.,top)
 # Original broad rear root stays0.45mm outside the invariant motorX span;
 # a2.4x5.5mm web and3mm platform connect the whole relocated spool.
 back=p.main_motor_front_x-p.motor_length;root=b.box(back-2.85,back-.45,-61.,-55.5,20.,43.5);bridge=b.box(x+2.,back-.45,-61.,y+3.5,40.5,43.5);platform=b.box(x-3.35,x+2.95,y-8.,y+8.,40.5,43.5);floor=b.fuse([Part.makeCylinder(4.,2.,V(x,yy,41.5))for yy in(y-5,y+5)]+[b.box(x-4,x+4,y-5,y+5,41.5,43.5)])
 q=b.fuse([q,root,bridge,platform,floor]);assert q.isValid()and len(q.Solids)==1;sh[key]=q;rows.append({'name':key,'x':x,'y':y,'top':top,'rooted_shape_volume':q.Volume})
 for other in names:pairs.append((key,other))
rr=check_pairs(sh,pairs,workers=2)
for row in rows:row['hits']=[{'other':bb,'volume':v.volume}for(a,bb),v in zip(pairs,rr)if a==row['name']and v.volume>.01]
r={'complete':len(rr)==len(pairs),'rows':rows,'clear':[q for q in rows if not q['hits']]};(O/'main_coil_search.json').write_text(json.dumps(r,indent=2));print('MAIN_SEARCH_CLEAR',r['clear'],flush=True)
