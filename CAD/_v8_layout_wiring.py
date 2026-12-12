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
port,web=b.layout_battery_wire_tools(p);newframe=ss['PendulumFrame'];front=b.layout_battery_rigid_roots(p);left=None;right=None
report={'ready':False,'status':'exact_saved_candidate_verification','candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'frame':{'valid':newframe.isValid(),'solids':len(newframe.Solids),'volume':newframe.Volume,'pieces':[{'volume':q.Volume,'bounds':[q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax]}for q in newframe.Solids]},'wires':{},'batches':{}}
def write():(O/'layout_wiring.json').write_text(json.dumps(report,indent=2))
newframe.exportBrep(str(O/'proposed_frame.brep'));write()
from _v8_layout_wire_geometry import make_leads
leads,wire_rows=make_leads(b,p);ss.update(leads);names=list(leads)
for key,row in wire_rows.items():
 ss[key].exportBrep(str(O/(key+'.brep')))
 report['wires'][key]=row
write()
def batch(n,sh,pairs):
 rr=check_pairs(sh,pairs,workers=3);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.01];report['batches'][n]={'passed':not hits,'rows':rows,'hits':hits};write();print(n,len(hits),flush=True)
batch('3mm_OD_R8plus_leads_all_physical_proposedFrame',ss,[(n,k)for n in names for k in physical]+[(names[0],names[1])])
# Added rigid bypass is checked separately before relying on old clearances.
add=front;ss['addedRigidRoots']=add;batch('new_broad_rigid_roots_clear_stock',ss,[('addedRigidRoots',n)for n in physical-{'PendulumFrame'}])
# Conservative full radial envelope is small for this upper route.
sh={'ShellRightJ':ss['ShellRightJ'],'ShellLeftJ':ss['ShellLeftJ']};pairs=[]
for name in names:
 q=ss[name];bb=q.BoundBox;rad=math.hypot(max(abs(bb.YMin),abs(bb.YMax)),max(abs(bb.ZMin),abs(bb.ZMax)))+.05;key=name+'allShellAngles';sh[key]=Part.makeCylinder(rad,bb.XLength+.1,V(bb.XMin-.05,0,0),V(1,0,0));pairs.extend((key,n)for n in('ShellRightJ','ShellLeftJ'))
batch('conservative_all_shell_rotation_envelopes',sh,pairs)
report['WS_axial_separation_mm']=min(ss[n].BoundBox.YMin for n in('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainerR','GCoinRetainerL','GWSMotorKeeper'))-max(ss[n].BoundBox.YMax for n in names)
report['assumptions']={'battery_lead_end':'short end faces+Z; wire pair laid from negativeY into open port before main module','wire_OD_mm':3.,'radial_margin_mm':.1,'actual_free_lead_length':'Not measured; centreline requirement above plus handling slack must be available.'}
report['ready']=report['frame']['valid']and report['frame']['solids']==1 and report['WS_axial_separation_mm']>.1 and all(q['valid']and q['solids']==1 and q['minimum_sampled_bend_radius_mm']>=8 and abs(q['volume_mm3']-q['analytic_pipe_volume_mm3'])<.1 for q in report['wires'].values())and all(q['passed']for q in report['batches'].values());write();print('EXACT_SAVED_WIRING_READY',report['ready'],flush=True)
