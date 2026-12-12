"""Locate the actual remaining stepdown release contact, with saved geometry."""
import os,sys,json
from pathlib import Path
import FreeCAD as App
import ballgen8_functional,ballgen8_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);V=App.Vector
d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params);frame=d.PendulumFrame.Shape.copy()
b=bg.board(p,'stepdown');u0,u1,v0,v1=bg.ends(b);ua=u0-p.board_fit-p.tray_wall;ub=u1+p.board_fit+p.tray_wall;vhat=bg.rot(b['th']).multVec(V(0,1,0));rail=bg.placed(bg.rail_u(p,b,-1,ua,ub,True)[0],b['th']);material=frame.common(rail);fixed=frame.cut(rail);rows=[]
for delta in(.3,1.2):
 M=App.Matrix();k=delta/(ub-(u0-p.board_fit));M.A21=vhat.y*k;M.A31=vhat.z*k;M.A24=-vhat.y*k*ub;M.A34=-vhat.z*k*ub
 moving=material.transformGeometry(M);overlap=fixed.common(moving);item={'delta':delta,'volume':overlap.Volume,'solids':[]}
 for s in overlap.Solids:
  pts=[v.Point for v in s.Vertexes];c=s.CenterOfMass
  item['solids'].append({'volume':s.Volume,'com':list(c),'strict_inside_fixed':fixed.isInside(c,1e-7,False),'strict_inside_moving':moving.isInside(c,1e-7,False),'vertex_bounds':[[min(getattr(q,a)for q in pts),max(getattr(q,a)for q in pts)]for a in('x','y','z')],'vertices':[list(q)for q in pts]})
 rows.append(item);overlap.exportBrep(str(O/('overlap'+str(delta)+'.brep')))
(O/'stepdown_contact.json').write_text(json.dumps({'geometry':{'u0':u0,'u1':u1,'ua':ua,'ub':ub,'vhat':list(vhat)},'rows':rows},indent=2));print(json.dumps(rows),flush=True)
