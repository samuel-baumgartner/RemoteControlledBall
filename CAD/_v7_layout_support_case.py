"""Exact native layer mapping and open cradle support/coin access."""
import os,sys,json,hashlib,itertools,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
flags=json.loads((R/'revision_layout_v7/evidence/final/print/layout_layers.json').read_text())
r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'frame_islands':[],'batches':{}}
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
names=['GCableRibs','GArmSaddle','GElectronicsTrays','GCNCEntryLeaf','GESPEntryLeaf','GPCBBridges','GPCBLeftBypass','GMainLatchHooks','GMainForkAnchors','GLidCounterfaces','MainHolderBox','Spine','GWebMain','GWebSled','GSledBlock','GSwitchHolderA','GSwitchHolderB']
sh={n:world(d.getObject(n))for n in names};sh['BatteryCase']=world(d.BatteryCase);sh['GArmPlateR']=world(d.GArmPlateR)
pairs=[];mapping={}
frame=next(q for q in flags['parts']if Path(q['file']).stem=='PendulumFrame')
for i,q in enumerate(frame['floating_islands']):
 x0,y0,x1,y1=q['bounds_xy_mm'];z=q['z_mm'];a=V(z-.1-74.5,y0,-x1);bb=V(z+.1-74.5,y1,-x0)
 item={'index':i,**q,'assembly_bounds_xyz_mm':[a.x,bb.x,a.y,bb.y,a.z,bb.z]};r['frame_islands'].append(item);key='island'+str(i);mapping[key]=item;sh[key]=Part.makeBox(bb.x-a.x,bb.y-a.y,bb.z-a.z,a)
 for n in names:pairs.append((key,n))
values=check_pairs(sh,pairs,workers=2)
for(a,bb),v in zip(pairs,values):
 assert math.isfinite(v.volume)and v.volume>=-1e-6
 if v.volume>.001:mapping[a].setdefault('contributors',[]).append({'feature':bb,'volume_mm3':v.volume})
pairs=[]
for i,(x,z,y0,y1)in enumerate(b.arm_coin_tubes(p)):
 end=y0+b._coin_count(p,y0,y1)*p.arm_coin_thickness-.3;start=b.ws_geom(p)['y0']-20.;key='coin_support'+str(i);sh[key]=Part.makeCylinder(9.5,end-start,V(x,start,z),V(0,1,0));pairs.append((key,'BatteryCase'))
for dist in(0.,.2,.5,1.,2.,5.,10.,20.,40.,60.):
 key='coins_entry'+str(dist);sh[key]=world(d.GCoins);sh[key].translate(V(0,-dist,0));pairs.append((key,'BatteryCase'))
g=b.ws_geom(p);sh['sun_support_rear_Dopening']=b.d_section_cyl(p.ws_key_radius,g['gy0']-10.,g['gy1']-1.95,0.);pairs.append(('sun_support_rear_Dopening','GArmPlateR'))
# U-shaped motor/pinion fork remains open from below before the motor.
# A 9 mm gauge reaches the exposed inner waist roof from the lower opening.
sh['fork_support_from_below']=Part.makeCylinder(4.5,65.-g['d'],V(0,g['gy1']+2.3,-65.),V(0,0,1));pairs.append(('fork_support_from_below','BatteryCase'))
sh['fork_roof_pick_from_below']=Part.makeCylinder(.65,65.-g['d']+4.3,V(0,g['gy1']+2.3,-65.),V(0,0,1));pairs.append(('fork_roof_pick_from_below','BatteryCase'))
values=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume_mm3':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,values)];r['batches']['cradle_support_and_coin_access']={'complete':len(values)==len(pairs),'rows':rows,'hits':[q for q in rows if q['volume_mm3']>.001]}
r['coin_support_extraction_diameter_mm']=19.;r['coin_bore_diameter_mm']=p.arm_coin_diameter+2*p.arm_coin_fit;r['fork_support_opening_probe_mm']=9.;r['ready']=not r['batches']['cradle_support_and_coin_access']['hits'];(O/'layout_support_case.json').write_text(json.dumps(r,indent=2));print('CASE SUPPORT',r['ready'],r['batches']['cradle_support_and_coin_access']['hits'],flush=True)
