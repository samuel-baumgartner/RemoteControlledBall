"""Conservative continuous 100 mm loading sweep, using Bezier convex-hull boxes."""
import os,sys,json,ast,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_practical as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);g=b.xt60_geom(p)
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
blockers={'PendulumFrame','SideMotorR','SideMotorL','GArmPinionR','GArmPinionL','GArmLidR','GArmLidL'};sh={n:world(n)for n in blockers};frame=sh['PendulumFrame'];B=b.bay_geom(p);root=B['zo0']+p.battery_tongue_length;ym=(B['y0']+B['y1'])/2;tw=p.battery_tongue_width/2;roi=b.box(p.battery_x+B['xb']-p.battery_snap-.2,p.battery_x+B['xo']+.1,ym-tw-.001,ym+tw+.001,B['zo0']-.1,root);M=A.Matrix();M.A13=-1.2/p.battery_tongue_length;M.A14=1.2*root/p.battery_tongue_length;sh['PendulumFrame']=frame.cut(roi).fuse(frame.common(roi).transformGeometry(M));xt=world('GXT60');tail=xt.common(b.box(-100,100,-100,100,g['zr']+.1,g['zr']+8.1)).BoundBox;tx=(tail.XMin+tail.XMax)/2;ty=(tail.YMin+tail.YMax)/2;zt=tail.ZMax;r={'lead_shapes':{}}
source=(R/'_v8_practical_loading.py').read_text();tree=ast.parse(source);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='lead_at');code='\n'.join(source.splitlines()[fn.lineno-1:fn.end_lineno]);code=code.replace('return q','return q,curves,[(F,G),(Q,H)]');exec(code)
pairs=[];pieces=[]
def add(name,points,rad):
 mn=[min(q[j]for q in points)-rad for j in range(3)];mx=[max(q[j]for q in points)+rad for j in range(3)];mn[2]-=100.;sh[name]=b.box(mn[0],mx[0],mn[1],mx[1],mn[2],mx[2]);pairs.extend((name,n)for n in blockers)
for sg in(-1,1):
 q,curves,lines=lead_at(sg,0.)
 for i,c in enumerate(curves):
  for k in range(64):
   cc=c.copy();cc.segment(k/64,(k+1)/64);add(f'lead{sg}:curve{i}:{k}',cc.getPoles(),1.6)
 for i,line in enumerate(lines):add(f'lead{sg}:line{i}',line,1.6)
for name,q in [('pack',world('Battery')),('parkedPlug',xt)]:
 if name=='parkedPlug':q.translate(V(0,-65-ty,2.))
 bb=q.BoundBox;add(name,[V(bb.XMin,bb.YMin,bb.ZMin),V(bb.XMax,bb.YMax,bb.ZMax)],0.)
rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.000001];report={'ready':not hits,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'loading_helper_sha256':hashlib.sha256((R/'_v8_practical_loading.py').read_bytes()).hexdigest(),'scope':'Every exact Bezier interval is contained in its control-point convex hull. Each hull box expanded 1.6 mm contains the full 3.2 mm cable envelope. Sweeping every box 100 mm along minus Z conservatively contains every continuous loading pose; pack and entire parked mated plug use enclosing swept boxes. All side motors, pinions and lids remain installed. Cable-cable and cable-pack contacts are checked at the common rigid pose in layout_loading.json.','rows':rows,'hits':hits};(O/'loading_continuous_sweep.json').write_text(json.dumps(report,indent=2));print('CONTINUOUS_LOADING_SWEEP',report['ready'],'hits',len(hits),flush=True)
