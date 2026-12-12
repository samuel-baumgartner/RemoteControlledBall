import os,sys,json
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R),str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
import _v8_cnc_latch_design as design
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/diagnostic_014512/Ball_v8_failed_recompute.FCStd'));p=bg.P(d.Params)
base=Part.Shape();base.read(str(R/'screwfree_v8/diagnostic_014512/fresh_corrected_frame.brep'));base=base.cut(design.slot(p));frame=base.fuse(design.leaf(p));released=base.fuse(design.leaf(p,1.4))
r={'parts':{},'samples':[]}
for name,sh in [('frame',frame),('released_frame',released),('leaf',design.leaf(p)),('released_leaf',design.leaf(p,1.4))]:r['parts'][name]={'valid':sh.isValid(),'solids':len(sh.Solids),'volume':sh.Volume,'pieces':[{'volume':ss.Volume,'bounds':str(ss.BoundBox)}for ss in sh.Solids]};sh.exportBrep(str(O/(name+'.brep')))
print('PARTS',r['parts'],flush=True)
def test(label,sh,pairs,positive=False):
 rows=check_pairs(sh,pairs,workers=3);item={'label':label,'positive':positive,'results':[{'pair':pair,'volume':row.volume,'bounds':row.bounds}for pair,row in zip(pairs,rows)]};r['samples'].append(item);print('TEST',label,[row.volume for row in rows],flush=True)
physical=['BatteryCase','GArmPlateR','WSGearPrint','MainGear','GSideExtR','GSideExtL','GArmR','GArmL','CapR','CapL','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL','SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','Battery','GSwitchA','GSwitchB','GXT60','GCoins']
test('nominal',{'frame':frame,**{n:d.getObject(n).Shape for n in physical}},[('frame',n)for n in physical])
b=bg.board(p,'cnc');rot=bg.rot(b['th']).Rotation
for axis in range(3):
 for sign in(-1,1):
  delta=[0,0,0];delta[axis]=sign*.8;sh=d.GBoard_cnc.Shape.copy();sh.translate(rot.multVec(App.Vector(*delta)));test('cnc_capture_'+str(axis)+str(sign),{'board':sh,'frame':frame},[('board','frame')],True)
for distance in(0,.3,1,2,4,8,16,32,64,80):
 sh=d.GBoard_cnc.Shape.copy();sh.translate(App.Vector(-distance,0,0));test('cnc_released_entry_'+str(distance),{'board':sh,'frame':released},[('board','frame')])
r['ready']=all(v['valid']and v['solids']==1 for v in r['parts'].values())and all(all(v['volume']>.001 for v in x['results'])if x['positive']else all(v['volume']<.001 for v in x['results'])for x in r['samples'])
(O/'cnc_latch_probe.json').write_text(json.dumps(r,indent=2));print('CNC_LATCH_READY',r['ready'],flush=True)
