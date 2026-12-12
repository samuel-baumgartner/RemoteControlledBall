"""Preconnected battery loading: plug remains outside the open rear channel.

Two3mmOD leads use3.2mm envelopes and8mm bends. Entire original matedXT60
pair is a conservative parked-plug shape. Main module, WS assembly, boards
and shells are fitted later. Lead handoff uses the exposed opening; actual
free lead length/slack and flexible-wire manipulation need physical checking.
"""
import os,sys,json,math,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
blockers={'PendulumFrame','SideMotorR','SideMotorL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL'};ss={n:world(n)for n in blockers};battery=world('Battery');xt=world('GXT60');B=b.bay_geom(p);g=b.xt60_geom(p);tail=xt.common(b.box(-100,100,-100,100,g['zr']+.1,g['zr']+8.1)).BoundBox;tx=(tail.XMin+tail.XMax)/2;ty=(tail.YMin+tail.YMax)/2;zt=tail.ZMax;axis=V(-p.battery_x,-20,0);axis.normalize();normal=V(-axis.y,axis.x,0)
r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'assumptions':{'lead_end':'short end+Z','main_module_WS_boards_shells':'absent during battery loading','side_motors_pinions_lids':'installed','plug':'held unclocked atY−65mm,2mm above track height; same-length broad U leads, pack and plug rise together','actual_free_lead_length':'User confirmed available lead length is sufficient; preserve checked routing','flexible_wire_handoff':'Reposition loose leads through fully open rear/upper port, then setfinalcheckedarch; flexible tension not simulated.'},'release_states':[],'lead_shapes':{},'batches':{}}
def write():(O/'layout_loading.json').write_text(json.dumps(r,indent=2))
frame=ss['PendulumFrame'];root=B['zo0']+p.battery_tongue_length;ym=(B['y0']+B['y1'])/2;tw=p.battery_tongue_width/2;roi=b.box(p.battery_x+B['xb']-p.battery_snap-.2,p.battery_x+B['xo']+.1,ym-tw-.001,ym+tw+.001,B['zo0']-.1,root);background=frame.cut(roi);leaf=frame.common(roi)
for amount in(0.,.3,.6,.9,1.2):
 M=A.Matrix();M.A13=-amount/p.battery_tongue_length;M.A14=amount*root/p.battery_tongue_length;released=background.fuse(leaf.transformGeometry(M));r['release_states'].append({'amount':amount,'valid':released.isValid(),'solids':len(released.Solids),'volume_delta':released.Volume-frame.Volume})
ss['PendulumFrame']=released;parts={'pack':battery};park=xt.copy();park.translate(V(0,-65-ty,2.));parts['parkedPlug']=park
def lead_at(sg,dist):
 y0=ty+20.;z0=p.battery_z0+p.battery_length;rx=13.+sg*1.75;ry=12.-sg*1.75;rz=12.+sg*1.75;k=.5522847498307936
 P0=V(p.battery_x,y0+sg*1.75,z0);E=V(-.6,y0-13.,z0+rx);F=V(-.6,y0-26.-sg*1.75,z0);G=F+V(0,0,-12.);Q=V(-.6,y0-38.,z0-24.+sg*1.75);end=V(tx,-65-sg*3.5,z0-36.);H=V(-.6,end.y+rz,Q.z)
 curves=[]
 for poles in([P0,P0+V(0,0,rx*k),E+V(0,rx*k,0),E],[E,E+V(0,-rx*k,0),F+V(0,0,rx*k),F],[G,G+V(0,0,-ry*k),Q+V(0,ry*k,0),Q],[H,H+V(0,-rz*k,0),end+V(0,0,rz*k),end]):
  c=Part.BezierCurve();c.setPoles(poles);curves.append(c)
 radii=[1/c.curvature(i/400)for c in curves for i in range(401)if c.curvature(i/400)>1e-9];path=Part.Wire([curves[0].toShape(),curves[1].toShape(),Part.makeLine(F,G),curves[2].toShape(),Part.makeLine(Q,H),curves[3].toShape()]);profile=Part.Wire([Part.makeCircle(1.6,P0,V(0,0,1))]);q=path.makePipeShell([profile],True,False);q.translate(V(0,0,-dist));name='lead'+str(sg)+'@'+str(dist);r['lead_shapes'][name]={'valid':q.isValid(),'solids':len(q.Solids),'required_centreline_length_mm':path.Length,'minimum_bend_radius_mm':min(radii),'volume_delta_from_analytic_mm3':q.Volume-math.pi*1.6**2*path.Length};return q
write()
def batch(name,sh,pairs,mode='clear'):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if(q['volume']<.001 if mode=='capture'else q['volume']>.01)];r['batches'][name]={'passed':not hits,'rows':rows,'hits':hits};write();print(name,'hits',len(hits),flush=True)
sh=dict(ss);pairs=[]
for dist in(100.,80.,64.,48.,32.,24.,16.,12.,8.,6.,4.,2.,1.,.5,.2,0.):
 for name in('pack','parkedPlug','lead-1','lead1'):
  key=name+'@'+str(dist)
  if name.startswith('lead'):q=lead_at(int(name[4:]),dist)
  else:
   q=parts[name].copy()
   q.translate(V(0,0,-dist))
  sh[key]=q;pairs.extend((key,n)for n in blockers)
 for a,bb in[('lead-1','lead1'),('lead-1','parkedPlug'),('lead1','parkedPlug'),('pack','lead-1'),('pack','lead1')]:pairs.append((a+'@'+str(dist),bb+'@'+str(dist)))
batch('pack_preconnected_leads_and_parked_full_plug_raise_together',sh,pairs)
# Once pack seated, the unplugged connector is kept outside, unclocked,
# centered, lowered and slid through its proven open-Y track. Flexible leads
# remain loose in the exposed rear slot until final routing.
sh=dict(ss);nom=b.integral_xt60_latches(p);sh['PendulumFrame']=sh['PendulumFrame'].cut(nom).fuse(b.integral_xt60_latches(p,1.8));pairs=[];pivot=V(tx,ty,zt)
for angle in(0.,):
 q=xt.copy();q.rotate(pivot,V(0,0,1),angle);q.translate(V(0,-65-ty,2.));key='plugUnclock'+str(angle);sh[key]=q;pairs.extend((key,n)for n in blockers)
for i in range(11):
 q=xt.copy();q.translate(V(0,-65-ty,2.));key='plugCenter'+str(i);sh[key]=q;pairs.extend((key,n)for n in blockers)
for z in(2.,1.5,1.,.5,0.):
 q=xt.copy();q.translate(V(0,-65-ty,z));key='plugLower'+str(z);sh[key]=q;pairs.extend((key,n)for n in blockers)
for y in(-65-ty,-48.,-32.,-24.,-16.,-8.,-4.,-2.,-1.,-.5,0.):
 q=xt.copy();q.translate(V(0,y,0));key='plugTrack'+str(y);sh[key]=q;pairs.extend((key,n)for n in blockers)
batch('parked_connector_handoff_to_open_track',sh,pairs)
r['ready']=all(q['valid']and q['solids']==1 and abs(q['volume_delta'])<.02 for q in r['release_states'])and all(q['valid']and q['solids']==1 and q['minimum_bend_radius_mm']>=7.99999 and abs(q['volume_delta_from_analytic_mm3'])<.1 for q in r['lead_shapes'].values())and all(q['passed']for q in r['batches'].values());write();print('PRECONNECTED_LOADING_READY',r['ready'],flush=True)
