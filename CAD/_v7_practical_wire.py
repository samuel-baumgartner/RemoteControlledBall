"""Diagnostic 3mm connected pack leads,8mm centerline bends,open rear notch."""
import os,sys,json,math,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/os.environ.get('V7_LAYOUT_NATIVE','revision_practical_v7/candidate/Ball_v7.FCStd');d=A.openDocument(str(src));p=b.P(d.Params);physical=set()
for node in ast.parse((R/'_v7_practical.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
sh={n:world(n)for n in physical};r={'ready':False,'diagnostic_only':src.parent.name!='candidate','candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'wire_diameter_mm':3.,'min_centerline_bend_mm':8.,'assumptions':['Two stock leads exit upper short face near center, each3mm outerdiameter. User confirmed the short-side exit and sufficient lead length. Existingpreconnected XT laysin from rear−Y notch; no plugthreading.'],'batches':{}}
# Two exterior notches allow preconnected leads to lay in from−Y.
port=b.box(p.battery_x-6.,p.battery_x+6.,-12.,13.,p.battery_z0+p.battery_length-.5,6.)
geom=b.xt60_geom(p);xm=geom['x0']+p.xt60_fit+p.xt60_width/2;yt=geom['y0']+p.xt60_fit+p.xt60_thickness/2
webslot=b.layout_main_wire_notch(p)
brace=b.layout_wire_root_band(p)
frame=sh['PendulumFrame'] if src.parent.name=='candidate'else sh['PendulumFrame'].fuse(brace).cut(port).cut(webslot);r['frame']={'valid':frame.isValid(),'solids':len(frame.Solids),'net_volume_change_mm3':frame.Volume-sh['PendulumFrame'].Volume,'port':'open−Y,12mmXwide','main_web_slot':'open−Y,8mmXwide','reinforcement':'frontY13..18.6 rootband6mmZthick'};sh['port_frame']=frame
start=V(p.battery_x,yt+17,3.);end=V(xm,yt,3.);mid=(start+end)/2;radius=(end-start).Length/2
s0=V(start.x,start.y,p.battery_z0+p.battery_length);end0=V(end.x,end.y,geom['zr']+8)
path=Part.Wire([Part.makeLine(s0,start),Part.Arc(start,mid+V(0,0,radius),end).toShape(),Part.makeLine(end,end0)])
r['route']={'battery_x_mm':p.battery_x,'exit_y_mm':yt+16,'xt_center_mm':list(end0),'bundle_outer_diameter_mm':6.,'two_leads_outer_diameter_mm':3.,'bundle_bend_mm':radius,'individual_centerline_min_bend_bound_mm':radius-1.5,'lead_length_mm':path.Length,'recommended_extra_service_slack_mm':10.,'vertices_mm':[list(s0),list(start),list(mid+V(0,0,radius)),list(end),list(end0)]}
profile=Part.Wire([Part.makeCircle(3.,s0,V(0,0,1))]);wire=path.makePipeShell([profile],True,False);assert wire.isValid()and len(wire.Solids)==1;sh['wireBundle']=wire
pairs=[]
for wire in('wireBundle',):
 for other in physical-{'PendulumFrame'}:pairs.append((wire,other))
 pairs.append((wire,'port_frame'))
values=check_pairs(sh,pairs,workers=2);r['batches']['installed']=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,values)];r['hits']=[q for q in r['batches']['installed']if q['volume']>.01]
ss={'wireBundle':sh['wireBundle']};pairs=[]
for angle in range(-90,91,3):
 for n in ('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'):
  key=n+str(angle);ss[key]=b.ry(sh[n],angle)
  for wire in('wireBundle',):pairs.append((wire,key))
values=check_pairs(ss,pairs,workers=2);r['batches']['swing']=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,values)];r['swing_hits']=[q for q in r['batches']['swing']if q['volume']>.01]
r['ready']=r['frame']['valid']and r['frame']['solids']==1 and not r['hits']and not r['swing_hits'];(O/'practical_wire.json').write_text(json.dumps(r,indent=2));print('WIRE',r['ready'],r['hits'],r['swing_hits'],flush=True)
