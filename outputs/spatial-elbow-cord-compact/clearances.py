from build import *
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));mins={}
pairs=[('GArmLinkR','Cord_root_'+sg+'_turn_'+part+'_R') for sg in ['p','m'] for part in ['wheel','bearing','pin','retainer']]+[('GArmLinkR','GArmR'),('Cord_root_p_screw_R','Cord_root_p_incoming_R')]
for a,b in pairs:
 za=neutral(d.getObject(a));zb=neutral(d.getObject(b));samples=[]
 for q in range(0,51,5):
  z=za.copy(False);z.Placement=rt(H,S,q);samples.append([q,z.distToShape(zb)[0]])
 mins[a+' / '+b]={'minimum_sampled_distance_mm':min(v for q,v in samples),'samples_root_deg_distance_mm':samples}
r={'passed':all(e['minimum_sampled_distance_mm']>1e-5 for e in mins.values()),'critical_pairs':mins,'scope':'Root motion samples5deg; same geometry reflected on left. No assertion of positive minimum in unsampled intervals. Exact analytic continuous shell and cross-side bounds are geometry-evidence.json. Full combined mechanical/environment grids in validation/environment.json. Physical fits and cord-groove finishing untested.','unexamined_ranges':'Between root/fold grid points up to5deg (nearest sample<=2.5deg per axis); shoulder between sampled0/60deg for chassis interfaces; no universal continuous swept collision certificate.'}
(ROOT/'moving-clearances.json').write_text(json.dumps(r,indent=2));assert r['passed'],r
