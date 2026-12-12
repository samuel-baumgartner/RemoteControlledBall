"""Map every actual changed-mesh island through exact print transforms."""
import os,sys,json,hashlib,itertools,math
from pathlib import Path
import FreeCAD as A,Part,Mesh,MeshPart
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;B=R/'revision_practical_v7';src=B/'candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);flags=json.loads((B/'evidence/practical_layers.json').read_text());manifest=json.loads((B/'candidate/print_checks/manifest.json').read_text());by={x['part']:x for x in manifest['parts']};sh={};pairs=[];rows=[];transforms={}
features={o.Name:o.Shape.copy()for o in d.Objects if hasattr(o,'Shape')and not o.Shape.isNull()and(hasattr(o,'Kind')or o.Name in('MainHolderBox','Spine','CapDiscCutR','CapDiscCutL','CapFlareR','CapFlareL','AxleR','AxleL'))}
# Final post-boolean coil material comes from these normal Params builders.
features.update(IntegralXTLeafR=b.integral_xt_leaf(p,1),IntegralXTLeafL=b.integral_xt_leaf(p,-1),IntegralXTRoot=b.integral_xt_root(p),CompleteSideCoilR=b.top_winder(p,1),CompleteSideCoilL=b.top_winder(p,-1),CompleteMainCoil=b.layout_main_winder(p));features={name:Part.makeCompound([shape])for name,shape in features.items()};sh.update(features)
bounds=lambda bb:[bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax]
for entry in flags['parts']:
 n=Path(entry['file']).stem;q=d.getObject(n).Shape.copy()
 if n=='PendulumFrame':rot=A.Rotation(V(0,1,0),-90)
 elif n in('BatteryCase','GArmPlateR'):rot=A.Rotation(V(1,0,0),90)
 elif n.startswith('GArmLid'):rot=A.Rotation(V(1,0,0),180)
 else:
  rot=A.Rotation(V(0,1,0),90)
  if n.endswith('L'):rot=rot.multiply(A.Rotation(V(0,1,0),180))
 q.Placement=A.Placement(V(),rot)*q.Placement;shift=-q.BoundBox.ZMin;q.translate(V(0,0,shift));mesh=MeshPart.meshFromShape(Shape=q,LinearDeflection=.08,AngularDeflection=.2,Relative=False);extra=-mesh.BoundBox.ZMin;mesh.translate(0.,0.,extra);shift+=extra;actual=Mesh.Mesh(str(B/'candidate/print_checks'/by[n]['file']));err=max(abs(x-y)for x,y in zip(bounds(mesh.BoundBox),bounds(actual.BoundBox)));assert err<1e-6,(n,err);transforms[n]={'mesh_sha256':entry['sha256'],'rotation_quaternion':list(rot.Q),'print_bed_shift_z_mm':shift,'bounds_error_mm':err}
 for i,flag in enumerate(entry['floating_islands']):
  x0,y0,x1,y1=flag['bounds_xy_mm'];z=flag['z_mm'];pts=[rot.inverted().multVec(V(x,y,zz-shift))for x,y,zz in itertools.product((x0-1e-5,x1+1e-5),(y0-1e-5,y1+1e-5),(z-.1,z+.1))];bb=A.BoundBox()
  for pt in pts:bb.add(pt)
  key=n+'_island'+str(i);sh[key]=Part.makeCompound([b.box(bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax)]);row={'part':n,'index':i,**flag,'source_mapping_bounds_xyz_mm':bounds(bb),'source_mapping_layer_half_thickness_mm':.1,'in_plane_STL_float32_roundoff_margin_mm':1e-5,'source_mapping_tolerance_basis':'Exact sampled0.2mm layer slab; compound wrappers preserve root placements and require exact Boolean overlap rather than surface-distance shortcut','contributors':[]};rows.append(row)
  for f,shape in features.items():
   fb=shape.BoundBox
   if bb.XMax>=fb.XMin and bb.XMin<=fb.XMax and bb.YMax>=fb.YMin and bb.YMin<=fb.YMax and bb.ZMax>=fb.ZMin and bb.ZMin<=fb.ZMax:pairs.append((key,f))
rr=check_pairs(sh,pairs,workers=2)
for row in rows:
 key=row['part']+'_island'+str(row['index']);row['contributors']=[{'feature':f,'volume_mm3':v.volume}for(a,f),v in zip(pairs,rr)if a==key and v.volume>.001]
# Confirm any unmapped sampled box directly on the caller, using exact
# saved geometry and the same parametric source shapes. Preserve any
# disagreement with the snapshot worker rather than inventing a match.
for row in rows:
 if row['contributors']:continue
 key=row['part']+'_island'+str(row['index'])
 for a,f in pairs:
  if a!=key:continue
  exact=sh[key].common(sh[f]);volume=exact.Volume
  assert math.isfinite(volume)and volume>=-1e-6
  if volume>.001:row['contributors'].append({'feature':f,'volume_mm3':volume,'method':'caller exact Boolean confirmation after empty snapshot mapping','snapshot_volume_mm3':next(v.volume for(pair,v)in zip(pairs,rr)if pair==(a,f))})
r={'ready':len(rr)==len(pairs)and all(row['contributors']for row in rows),'complete':len(rr)==len(pairs),'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'rows':rows,'print_transforms':transforms,'unmapped':[q for q in rows if not q['contributors']]};(O/'practical_layer_map.json').write_text(json.dumps(r,indent=2));print('ACTUAL_LAYER_MAPPING',r['ready'],'unmapped',r['unmapped'],flush=True)
