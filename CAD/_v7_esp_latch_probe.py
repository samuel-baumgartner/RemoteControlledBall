import os,sys,json,ast
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
import _v7_esp_latch_design as design
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
d=App.openDocument(str(R/'validation_v7_screwfree/checkpoint_v4/Ball_v7.FCStd'));p=bg.P(d.Params);base=d.PendulumFrame.Shape.copy().cut(design.slot(p));frame=base.fuse(design.leaf(p));released=base.fuse(design.leaf(p,.9));r={'ready':False,'geometry':design.geom(p),'parts':{},'batches':{}}
sh={'frame':frame,'released':released};physical=set()
for node in ast.parse((R/'_v7_screwfree.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
for n in physical:
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement().multiply(o.Placement.inverse()).multiply(s.Placement);sh[n]=s
for n,s in [('frame',frame),('released',released),('leaf',design.leaf(p)),('released_leaf',design.leaf(p,.9))]:
 r['parts'][n]={'valid':s.isValid(),'solids':len(s.Solids),'volume':s.Volume};s.exportBrep(str(O/(n+'.brep')))
def test(label,pairs,positive=False):
 rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':b,'volume':q.volume,'bounds':q.bounds}for(a,b),q in zip(pairs,rr)];hits=[q for q in rows if q['volume']<=.01]if positive else[q for q in rows if q['volume']>.01];r['batches'][label]={'hits':hits,'pair_volumes':rows};(O/'esp_latch_probe.json').write_text(json.dumps(r,indent=2));print(label,'hits',hits,flush=True)
test('nominal',[('frame',n)for n in physical-{'PendulumFrame','GArmPlateR'}])
b,uc,hw,v0,v1,n0,n1,web=design.geom(p);rotation=bg.rot(b['th']).Rotation
pairs=[]
for axis in range(3):
 for sign in(-1,1):
  key='capture'+str(axis)+str(sign);s=sh['GBoard_steck'].copy();s.translate(rotation.multVec(App.Vector(*(sign*.5 if i==axis else 0 for i in range(3)))));sh[key]=s;pairs.append((key,'frame'))
test('capture',pairs,True)
pairs=[]
for dist in (0.,.3,1.,2.,4.,8.,16.,32.,64.,80.):
 key='entry'+str(dist);s=sh['GBoard_steck'].copy();s.translate(rotation.multVec(App.Vector(0,dist,0)));sh[key]=s;pairs.append((key,'released'))
test('entry',pairs)
# Stock side motor and released lid still use the actual top column.
pairs=[]
for lift in (0.,1.,2.,5.,10.,20.,35.,50.,70.,90.):
 for stem in ('SideMotor','GArmLid'):
  n='motorpath'+stem+str(lift);s=sh[stem+'L'].copy()if stem=='SideMotor'else bg.sf_lid_released(p,-1,1.3);s.translate(App.Vector(0,0,lift));sh[n]=s;pairs.append((n,'frame'))
test('left_motor_column',pairs)
point=bg.rot(b['th']).multVec(App.Vector(uc+hw-2.,v1+1.2,(n0+n1)/2));sh['tool']=Part.makeCylinder(.5,4.0,point,App.Vector(1,0,0));sh['tool_background']=base;test('release_tool',[('tool','tool_background')]);sh['leaf']=design.leaf(p);test('release_tool_reaches_leaf',[('tool','leaf')],True)
r['ready']=all(v['valid']and v['solids']==1 for v in r['parts'].values())and all(not v['hits']for v in r['batches'].values());(O/'esp_latch_probe.json').write_text(json.dumps(r,indent=2));print('ESP READY',r['ready'],flush=True)
