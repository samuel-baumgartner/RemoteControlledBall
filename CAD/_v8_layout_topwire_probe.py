"""Read-only generous top-lead routing and open Frame port feasibility."""
import os,sys,json,ast,math,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params)
physical=set()
for node in ast.parse((R/'_v8_layout.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
ss={n:world(n)for n in physical};B=b.bay_geom(p);g=b.xt60_geom(p);tail=ss['GXT60'].common(b.box(-100,100,-100,100,g['zr']+.1,g['zr']+8.1)).BoundBox;tx=(tail.XMin+tail.XMax)/2;ty=(tail.YMin+tail.YMax)/2
port=b.box(p.battery_x-6,p.battery_x+6,-20,13,-9,6)
web=b.box(-5.8,3.5,-20,-3,-6,18)
front=b.box(min(p.battery_x-B['xo'],-p.ws_stub_radius-2.),max(p.battery_x+B['xo'],p.ws_stub_radius+2.),13,18.5,-3,3)
left=b.box(p.battery_x-B['xo'],p.battery_x-6,B['yo0'],13,B['z1'],B['z1']+3.)
right=b.box(p.battery_x+6,p.battery_x+B['xo'],B['yo0'],13,B['z1'],B['z1']+3.)
newframe=ss['PendulumFrame'].cut(port).cut(web).fuse(front).fuse(left).fuse(right);ss['PendulumFrame']=newframe
report={'ready':False,'status':'read_only_feasibility','candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'frame':{'valid':newframe.isValid(),'solids':len(newframe.Solids),'volume':newframe.Volume,'pieces':[{'volume':q.Volume,'bounds':[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax]}for q in newframe.Solids]},'wires':{},'batches':{}}
def write():(O/'topwire_probe.json').write_text(json.dumps(report,indent=2))
newframe.exportBrep(str(O/'proposed_frame.brep'));write()
baseZ=3.;start=V(p.battery_x,ty+20.,baseZ);end=V(0.,ty,baseZ);u=end-start;RADIUS=u.Length/2;u.normalize();normal=V(-u.y,u.x,0);mid=(start+end)/2+V(0,0,RADIUS);names=[]
for sg in(-1,1):
 off=normal*(sg*1.75);P0=V(start.x,start.y,p.battery_z0+p.battery_length)+off;S=start+off;E=end+off;Z0=-12.;P1=V(E.x,E.y,Z0);P2=V(tx,ty+sg*3.5,tail.ZMax);poles=[P1,P1+V(0,0,-11.5),P2+V(0,0,11.5),P2];curve=Part.BezierCurve();curve.setPoles(poles);radii=[1/curve.curvature(i/100)for i in range(1,100)if curve.curvature(i/100)>1e-9];arch=Part.BezierCurve();arch.setPoles([S,S+V(0,0,8),V(0.,ty+15,baseZ+14)+off,V(0.,ty+5,baseZ+14)+off,E+V(0,0,8),E]);aradii=[1/arch.curvature(i/400)for i in range(401)if arch.curvature(i/400)>1e-9];edges=[Part.makeLine(P0,S),arch.toShape(),Part.makeLine(E,P1),curve.toShape()];path=Part.Wire(edges);profile=Part.Wire([Part.makeCircle(1.6,P0,V(0,0,1))]);q=path.makePipeShell([profile],True,False);key='lead'+str(sg);ss[key]=q;names.append(key);q.exportBrep(str(O/(key+'.brep')));report['wires'][key]={'valid':q.isValid(),'solids':len(q.Solids),'path_length_mm':path.Length,'semicircle_radius_mm':min(aradii),'arch_type':'Smooth3Darch shifts into central gap before descending','arch_minimum_sampled_radius_mm':min(aradii),'bezier_minimum_sampled_radius_mm':min(radii),'start_mm':list(P0),'end_mm':list(P2),'volume':q.Volume,'analytic_volume':math.pi*1.6**2*path.Length}
write()
def batch(n,sh,pairs):
 rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.01];report['batches'][n]={'passed':not hits,'rows':rows,'hits':hits};write();print(n,len(hits),flush=True)
batch('3mm_OD_R8plus_leads_all_physical_proposedFrame',ss,[(n,k)for n in names for k in physical]+[(names[0],names[1])])
# Added rigid bypass is checked separately before relying on old clearances.
add=front.fuse(left).fuse(right);ss['addedRigidRoots']=add;batch('new_broad_rigid_roots_clear_stock',ss,[('addedRigidRoots',n)for n in physical-{'PendulumFrame'}])
# Conservative full radial envelope is small for this upper route.
sh={'ShellRightJ':ss['ShellRightJ'],'ShellLeftJ':ss['ShellLeftJ']};pairs=[]
for name in names:
 q=ss[name];bb=q.BoundBox;rad=math.hypot(max(abs(bb.YMin),abs(bb.YMax)),max(abs(bb.ZMin),abs(bb.ZMax)))+.05;key=name+'allShellAngles';sh[key]=Part.makeCylinder(rad,bb.XLength+.1,V(bb.XMin-.05,0,0),V(1,0,0));pairs.extend((key,n)for n in('ShellRightJ','ShellLeftJ'))
batch('conservative_all_shell_rotation_envelopes',sh,pairs)
report['ready']=report['frame']['valid']and report['frame']['solids']==1 and all(q['valid']and q['solids']==1 and q['semicircle_radius_mm']>=8 and q['bezier_minimum_sampled_radius_mm']>=8 for q in report['wires'].values())and all(q['passed']for q in report['batches'].values());write();print('TOPWIRE_READY',report['ready'],flush=True)
