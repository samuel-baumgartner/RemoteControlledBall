"""Full-perimeter usable cable bands and three actual turns per smooth spool."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
stocks=('ShellRightJ','ShellLeftJ','PendulumFrame','SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','GArmLidR','GArmLidL','CapR','CapL','Battery','GXT60','GArmPlateR');sh={n:world(n)for n in stocks};r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'batches':{},'coils':{}}
def write():(O/'practical_winding.json').write_text(json.dumps(r,indent=2))
def wrap(g,z,diam):
 x=g['x'];ya,yb=g['ys'];radius=p.winder_radius+diam/2+.2;parts=[]
 for yy,sign in((ya,-1),(yb,1)):
  ring=Part.makeTorus(radius,diam/2,V(x,yy,z),V(0,0,1));cut=b.box(x-radius-diam,x+radius+diam,yy-radius-diam,yy+.001,z-diam,z+diam)if sign<0 else b.box(x-radius-diam,x+radius+diam,yy-.001,yy+radius+diam,z-diam,z+diam);parts.append(ring.common(cut))
 parts.extend([Part.makeCylinder(diam/2,yb-ya,V(x+sign*radius,ya,z),V(0,1,0))for sign in(-1,1)]);return Part.makeCompound(parts)
def batch(label,pairs):
 rr=check_pairs(sh,pairs,workers=2);rows=[dict(a=a,b=bb,volume=v.volume)for(a,bb),v in zip(pairs,rr)];r['batches'][label]=dict(complete=len(rr)==len(pairs),rows=rows,hits=[q for q in rows if q['volume']>.001]);write()
pairs=[];turns=[];bands=[];bandkeys={}
for name in('R','L','Main'):
 g=b.winder_records(p)[name];diam=g['wire'];zs=(44.9,47.1,49.3)if name=='Main'else(32.65,34.05,35.45);r['coils'][name]={'wire_diameter_mm':diam,'turns':3,'turn_centres_z_mm':zs,'actual_turn_band_mm':[min(zs)-diam/2,max(zs)+diam/2],'actual_turn_band_height_mm':max(zs)-min(zs)+diam,'core_top_z_mm':g['z1']-p.winder_flare-p.winder_lip,'full_wrap_radius_mm':p.winder_radius+diam/2+.2,'per_turn_centreline_length_mm':2*(g['ys'][1]-g['ys'][0])+2*math.pi*(p.winder_radius+diam/2+.2),'retention_flare_mm':p.winder_flare,'lip_width_mm':2*(p.winder_radius+p.winder_flare)}
 for i,z in enumerate(zs):
  key=name+'_actual_turn'+str(i);sh[key]=wrap(g,z,diam);turns.append(key)
  for other in stocks:pairs.append((key,other))
 for i in range(3):
  for j in range(i+1,3):pairs.append((name+'_actual_turn'+str(i),name+'_actual_turn'+str(j)))
 # One continuous annular band conservatively contains every turn and
 # all gaps. Its whole perimeter and full usable height must clear Frame.
 za,zb=min(zs)-diam/2,max(zs)+diam/2;ya,yb=g['ys'];x=g['x'];ri=p.winder_radius+.2;ro=ri+diam
 def stadium(radius):return b.fuse([Part.makeCylinder(radius,zb-za,V(x,yy,za))for yy in(ya,yb)]+[b.box(x-radius,x+radius,ya,yb,za,zb)])
 key=name+'_complete_useful_band';sh[key]=stadium(ro).cut(stadium(ri));bands.append(key);pairs.append((key,'PendulumFrame'));r['coils'][name]['continuous_usable_band_z_mm']=[za,zb];r['coils'][name]['continuous_usable_band_height_mm']=zb-za
write();batch('three_actual_turns_and_complete_wrap_height_scan',pairs)
pairs=[]
for angle in range(-90,91,3):
 for stock in('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'):
  key=stock+'swing'+str(angle);sh[key]=b.ry(world(stock),angle)
  for band in bands:pairs.append((band,key))
batch('conservative_continuous_bands_containing_all_three_turns_full_WS_swing',pairs)
r['ready']=all(q['complete']and not q['hits']for q in r['batches'].values());write();print('USEFUL_WINDING',r['ready'],[(k,len(q['hits']))for k,q in r['batches'].items()],flush=True)
