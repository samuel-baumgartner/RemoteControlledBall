from apply_motors import *
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_connected.FCStd'));p=systems(d)['MainMotor'];s=world(d.MainMotor);f=world(d.PendulumFrame)
r={}
for shift in [0,.3,1,3]:
 q=s.copy();q.translate(p.Rotation.multVec(V(0,0,shift)));r[str(shift)]=q.common(f).Volume
for i in [0,1]:
 b=Part.Shape();b.importBrep(str(ROOT/f'MainMotor-tongue-{i}.brep'))
 r['tongue'+str(i)]=dict(v=b.Volume,present=b.common(f).Volume,bounds=str(b.BoundBox))
r['local_motor_bounds']=str(tx(s,p.inverse()).BoundBox)
(ROOT/'main-capture.json').write_text(json.dumps(r,indent=2));print(r)
