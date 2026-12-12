from build_compact_elbow import *
d=A.openDocument(str(ROOT/'Ball_v8_compact_elbows.FCStd'));s=Part.Shape();s.read(str(ROOT/'shoulder_interface.brep'));p=parts();q=p['arm'];v=q.common(s).Volume;gap=q.distToShape(s)[0]
print('mount',q.isValid(),len(q.Solids),gap,v,flush=True)
assert q.isValid() and len(q.Solids)==1 and v<1e-6 and gap>.14
r={'shoulder_fit_min_gap_mm':gap,'shoulder_intersection_mm3':v,'collar_od_mm':22,'collar_bore_mm':15.3,'key_pocket_mm':[2.3,1.5,1.5],'key_pocket_origin_mm':[100.5,7.1,1.3],'source_shoulder_unmodified':True}
(ROOT/'validation_mount.json').write_text(json.dumps(r,indent=2))
