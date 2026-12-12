"""Open exterior supports, actual coil material, connected cable lay-in routes."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
sh={n:world(n)for n in('PendulumFrame','GArmPlateR','CapR','CapL','SideMotorR','SideMotorL','MainMotor','WSMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','GArmLidR','GArmLidL','GXT60','Battery')};pairs=[];routes=[]
r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'routes':routes,'working_coils':{}}
def write():(O/'practical_access.json').write_text(json.dumps(r,indent=2))
def tool(name,target,start,axis,length,diam=1.3,purpose=''):
 assert length>0;sh[name]=Part.makeCylinder(diam/2,length,V(*start),V(*axis));pairs.append((name,target));routes.append(dict(name=name,target=target,start=start,axis=axis,length_mm=length,diameter_mm=diam,purpose=purpose))
# Both rooted sun leaves are exposed on the front face, before the swing
# motor module. The underleaf space is open toward the disk's lower edge.
end=b.ws_geom(p)['gy1']
for sign in(-1,1):
 tool('sun_release_front'+str(sign),'GArmPlateR',[sign*3.2,110.,-.3],[0,-1,0],110.-end-5.3,purpose='Front approach to integral leaf tip, then spread outward0.8mm')
 for z in(2.,6.,10.):
  tool('sun_underleaf'+str(sign)+str(z),'GArmPlateR',[sign*3.25,end+2.55,-40.],[0,0,1],40.+z,diam=.8,purpose='Before assembly: open lower disk edge into1.1mm underleaf gap; no captive support')
# Broad cap catches are entirely outside the holder. The7mm tangential
# width has open side access before shell closure. Probe stops0.2mm away.
he=b.holder_end(p)
for side,sx in(('R',1),('L',-1)):
 for idx,(y,z)in enumerate(b.cap_mount_points(p)):
  a=math.degrees(math.atan2(z,y));rotation=A.Rotation(V(1,0,0),a)
  tp=rotation.multVec(V(0,5.3,1.5))+V(0,y,z)
  tool('cap_tip_outboard_'+side+str(idx),'Cap'+side,[sx*110.,tp.y,tp.z],[-sx,0,0],110.-he-1.4,purpose='Shell/output assembly removed: outboard approach to broad free finger face, then lift radially1.2mm')
  rp=rotation.multVec(V(0,0.,21.5))+V(0,y,z)
  tool('cap_root_support_'+side+str(idx),'Cap'+side,[sx*125.,rp.y,rp.z],[-sx,0,0],125.-he-4.2,purpose='Loose cap: open outboard cleanup of broad full-width root ledge and3x3mm column')
  tool('cap_disc_support_'+side+str(idx),'Cap'+side,[sx*(he+5.),0.,z*.7],[0,1 if z>0 else -1,0],20.,purpose='Open loose cap disc underside cleanup away from tangential root column')
# Whole original working stadium spools: no cap/fork/native cut may clip them.
for name in('R','L','Main'):
 g=b.winder_records(p)[name];x=g['x'];ya,yb=g['ys'];top=g['z1'];bottom=g['z0'];coretop=top-p.winder_flare-p.winder_lip
 desired=b.winder(p,'y',V(x,(ya+yb)/2,0),yb-ya,bottom,top)
 if name!='Main':desired=b.top_winder(p,1 if name=='R'else -1)
 r['working_coils'][name]={'desired_volume_mm3':desired.Volume,'missing_saved_frame_volume_mm3':desired.cut(sh['PendulumFrame']).Volume,'full_flare_mm':p.winder_flare,'continuous_cap_width_mm':2*(p.winder_radius+p.winder_flare),'core_height_mm':coretop-bottom}
 assert r['working_coils'][name]['missing_saved_frame_volume_mm3']<.001
 # A3mm bundle's complete stadium wrap lies below the broad lip and above
 # roots. Connectors stay outside; it is placed from an open exterior side.
 z=coretop-2.;radius=p.winder_radius+1.7;parts=[]
 for yy,sg in((ya,-1),(yb,1)):
  ring=Part.makeTorus(radius,1.5,V(x,yy,z),V(0,0,1));half=b.box(x-radius-2,x+radius+2,yy-radius-2,yy+.001,z-2,z+2)if sg<0 else b.box(x-radius-2,x+radius+2,yy-.001,yy+radius+2,z-2,z+2);parts.append(ring.common(half))
 parts.extend([Part.makeCylinder(1.5,yb-ya,V(x+sign*radius,ya,z),V(0,1,0))for sign in(-1,1)])
 key='connected_wrap_'+name;sh[key]=Part.makeCompound(parts)
 for other in('PendulumFrame','SideMotorR','SideMotorL','MainMotor','GBoard_cnc','GBoard_steck','GBoard_stepdown','GArmLidR','GArmLidL'):pairs.append((key,other))
 # Side entry is horizontal at the usable body height, below the wide lip;
 # a vertical ray first reaches this point outside the lip.
 sign=-1 if name=='Main'else(1 if name=='R'else -1);ym=(ya+yb)/2
 start=x+sign*(p.winder_radius+p.winder_flare+8.);stop=x+sign*(radius+1.6)
 tool('coil_side_layin_'+name,'PendulumFrame',[start,ym,z],[-sign,0,0],abs(start-stop),diam=3.,purpose='Preconnected bundle laid sideways below flange; plug stays outside')
 tool('coil_top_layin_'+name,'PendulumFrame',[start,ym,90.],[0,0,-1],90.-z,diam=3.,purpose='Outside broad lip, cable can lower from above before sideways lay-in')
 # Cleanup reaches every underflare exterior, stopping before actual face.
 for zz in(coretop+.75,coretop+3.5,coretop+6.):
  radial=p.winder_radius+(zz-coretop)+.9;start=x+sign*30.;stop=x+sign*radial
  tool('coil_support_'+name+str(zz),'PendulumFrame',[start,ym,zz],[-sign,0,0],abs(start-stop),purpose='Open exterior support cleanup under original broad continuous flare')
# The cable wraps remain clear through the entire weight-shift range.
for angle in range(-90,91,3):
 for stock in('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'):
  key='swing_'+stock+str(angle);sh[key]=b.ry(world(stock),angle)
  for coil in('R','L','Main'):pairs.append(('connected_wrap_'+coil,key))
write();rr=check_pairs(sh,pairs,workers=2);r['rows']=[dict(a=a,b=bb,volume=v.volume,bounds=v.bounds)for(a,bb),v in zip(pairs,rr)];r['hits']=[q for q in r['rows']if q['volume']>.01];r['complete']=len(rr)==len(pairs);r['ready']=r['complete']and not r['hits'];write();print('PRACTICAL_ACCESS',r['ready'],r['hits'],flush=True)
