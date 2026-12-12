from build import *
import Mesh,MeshPart,collections
from mesh_regularize import regularize,repair_micro_intersections
for filename in ['validation.json','environment.json','routing-proof.json','geometry-evidence.json','persistence.json','fastener-clearance.json','slider-check/verification.json']:
 assert json.loads((ROOT/filename).read_text())['passed'],filename
assert json.loads((ROOT/'validation.json').read_text())['model_sha256']==hashlib.sha256((ROOT/'Ball_v8_spatial_elbows_compact.FCStd').read_bytes()).hexdigest(),'Final saved model must match collision-tested file'
D=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));k=json.loads((ROOT/'kinematics.json').read_text());out=ROOT/'stl';out.mkdir(exist_ok=True);manifest=[]
parts=[]
for side in ['R','L']:
 for name,axis,note in [('GArm'+side,X,'Supports required under the outboard rail, side-facing S guide forks, and root fork. Open access permits removal; ream all bearing/pin seats.'),('GArmLink'+side,S,'Root bore vertical. Support distal fork and X guide forks; remove support through the open forks. Inspect all 1.5mm-radius support legs.'),('Compact_fore_'+side,X,'Support the long forearm spine above the drum bed face and radial clamp bosses. Clean groove and smooth shoe pockets.'),('Cord_root_extension_'+side,X,'Source capstan axis vertical. Support radial clamp bosses and socket access recesses; keep both U-grooves smooth. Minimum groove wall1.1mm requires >=3 continuous qualified perimeters (e.g.0.35mm extrusion). Finish mating bore/cap to measured rub-free fit at nominal0.2mm radial gap; inspect sliced perimeters.'),('Cord_root_rear_coupler_'+side,X,'Large stub socket faces bed. Inspect bore step; remove any internal support through open ends; ream steel shaft seat.'),('Cord_fold_extension_'+side,X,'Stub socket faces bed. Support internal socket shoulder and radial clamp bosses; remove all support from the hollow sleeve.'),('Cord_shaft_cap_'+side,X,'Flat bearing cap; vertical screw holes on diameter9.4. Retained diameter13.6 gives nominal0.2mm radial clearance inside rotating bell. Measure/finish mating OD/bore, fully remove support/seams and verify full-turn rub-free rotation before fitting cords. Do not thin groove wall below1.1mm. Check seated bearing shoulder face and bolt clearance.')]:parts.append((name,axis,1,[name],note))
wheel_names=['Cord_'+p['name']+'_wheel_'+side for side in ['R','L'] for p in k['pulleys']]
parts.append((wheel_names[0],X,16,wheel_names,'Bearing axis vertical, seat lip on bed. Polish U-groove, press-fit coupon first; 0.02mm radial fit is a CAD assumption. Accessible bearing seat, no enclosed support.'))
for name,axis,quantity,instances,note in parts:
 s=neutral(D.getObject(name));assert s.isValid() and len(s.Solids)==1,name
 s2=s.removeSplitter()
 if s2.isValid() and len(s2.Solids)==1:s=s2
 rot=A.Rotation(axis,V(0,0,1));s.Placement=A.Placement(V(),rot);bb=s.BoundBox;trans=V(-bb.XMin,-bb.YMin,-bb.ZMin);s.Placement=A.Placement(trans,rot)
 mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.035,AngularDeflection=.15,Relative=False)
 bp,bf=mesh.Topology;before_facets=len(bf);before_volume=sum(bp[f[0]].dot(bp[f[1]].cross(bp[f[2]]))/6 for f in bf)
 mesh,repairs=regularize(mesh);used_deflection=.035
 mesh,local_repairs=repair_micro_intersections(mesh);repairs+=local_repairs
 assert not mesh.hasSelfIntersections(),(name,'tessellation self intersections')
 path=out/(('Guide_pulley_683ZZ_R5' if quantity==16 else name)+'.stl');mesh.write(str(path));check=Mesh.Mesh(str(path))
 points,faces=check.Topology;keys=[tuple(round(v,6)for v in p)for p in points];edges=collections.Counter();orient=collections.Counter();volume=0.;zero=0;parent=list(range(len(faces)));first={}
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for fi,f in enumerate(faces):
  a,b,c=[points[i]for i in f]
  if (b-a).cross(c-a).Length<1e-12:zero+=1;continue
  volume+=a.dot(b.cross(c))/6
  for i,j in [(f[0],f[1]),(f[1],f[2]),(f[2],f[0])]:
   aa,bb=keys[i],keys[j];edge=tuple(sorted([aa,bb]));edges[edge]+=1;orient[edge]+=1 if aa<bb else -1
   if edge in first:parent[find(fi)]=find(first[edge])
   else:first[edge]=fi
 bad=sum(v!=2 for v in edges.values());wrong=sum(v!=0 for v in orient.values())
 components=len({find(i)for i in range(len(faces))})
 assert components==1,(name,'disconnected mesh',components)
 assert abs(volume-s.Volume)/s.Volume<.01,(name,'mesh volume mismatch')
 assert bad==0 and wrong==0 and zero==0 and volume>0,(name,bad,wrong,zero,volume)
 manifest.append({'source_object':name,'instances':instances,'quantity':quantity,'file':str(path.relative_to(ROOT)),'material_role':'printed polymer prototype; qualify selected material','bed_transform_matrix':list(s.Placement.toMatrix().A),'supports_and_finishing':note,'facet_count_before_repair':before_facets,'facet_count_after_repair':len(faces),'mesh_volume_before_repair_mm3':before_volume,'mesh_volume_after_repair_mm3':volume,'repair_volume_delta_mm3':volume-before_volume,'repair_displacement_bound_mm':sum(rr.get('local_chord_and_separation_bound_mm',rr.get('max_vertex_shift_mm',rr.get('displacement_mm',0)))for rr in repairs),'linear_deflection_mm':used_deflection,'mesh_tangent_regularization':repairs,'triangles':len(faces),'connected_components':components,'closed_manifold':bad==0,'consistent_winding':wrong==0,'mesh_positive_volume_mm3':volume,'mesh_volume_vs_brep_relative_error':abs(volume-s.Volume)/s.Volume,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 print('PRINT MESH PASS',name,len(faces),flush=True)
(ROOT/'print-manifest.json').write_text(json.dumps({'passed':True,'physical_print_count':sum(p['quantity']for p in manifest),'stl_file_count':len(manifest),'units':'mm','orientation':'Each STL is already transformed into positive XY with minimumZ=0. No motors, bearings, cords, metal shafts, pins, clips, shoes or screws exported.','metal_fabrication_not_printed':['Original D6 root pins are custom steel; revised D6 distal pins are custom steel; STEP references and dimensions supplied in metal-fabrication.json/README','D3 source shafts, guide axles, inner-ring spacers and shoes are metal; source stators/motors/bearings/keepers/screws are not polymer prints'],'parts':manifest},indent=2))
