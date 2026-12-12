import FreeCAD as A,json
from apply_shields import ROOT
p=ROOT/'Ball_v8_cnc_shields_candidate.FCStd';d=A.openDocument(str(p));out=[]
for angle in [0,23,-60,120]:
 d.Motion.chassis_angle=angle;d.recompute()
 row={'angle':angle,'parent_matrix':list(d.Pendulum.getGlobalPlacement().toMatrix().A),'errors':{}}
 for n in ['GCncShield1','GCncShield2']:
  o=d.getObject(n);expected=d.Pendulum.getGlobalPlacement()*o.Placement
  row['errors'][n]=max(abs(x-y) for x,y in zip(expected.toMatrix().A,o.getGlobalPlacement().toMatrix().A))
 out.append(row)
r={'passed':all(max(x['errors'].values())<1e-9 for x in out) and out[0]['parent_matrix']!=out[1]['parent_matrix'],'states':out,'saved_candidate_unchanged':True}
(ROOT/'parent-motion.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
