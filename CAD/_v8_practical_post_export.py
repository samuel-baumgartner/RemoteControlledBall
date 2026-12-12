"""Fill only a bounded OCC tessellation seam; never edit native CAD surfaces."""
import os,sys,json,struct,hashlib,collections,argparse,math
from pathlib import Path
import FreeCAD as A,Part,MeshPart
V=A.Vector
ap=argparse.ArgumentParser();ap.add_argument('--native',type=Path);ap.add_argument('--kit',type=Path);args=ap.parse_args()
O=Path(os.environ['REMOTE_OUTPUT_DIR']);native=args.native or O/'Ball_v8.FCStd';kit=args.kit or O/'print_checks';sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest();nativesha=sha(native);manifest=json.loads((kit/'manifest.json').read_text());entry=next(q for q in manifest['parts']if q['part']=='PendulumFrame');file=kit/entry['file'];prior=sha(file);protected={q['file']:sha(kit/q['file'])for q in manifest['parts']if q['part']!='PendulumFrame'}
buf=file.read_bytes();n=struct.unpack_from('<I',buf,80)[0];assert len(buf)==84+50*n
edges=collections.defaultdict(list)
for i in range(n):
 q=struct.unpack_from('<12fH',buf,84+50*i);vs=[tuple(q[j:j+3])for j in(3,6,9)]
 if len(set(vs))<3:continue
 for a,b in zip(vs,vs[1:]+vs[:1]):edges[tuple(sorted((a,b)))].append((a,b))
assert all(len(v)<=2 for v in edges.values());opened=[v[0]for v in edges.values()if len(v)==1];report={'ready':False,'native_sha256':nativesha,'input_mesh_sha256':prior,'input_open_edge_count':len(opened),'patches':[],'method':'One tiny triangular tessellation seam closed with its reverse oriented boundary. Native CAD remains byteidentical; no smoothing, vertex welding, simplification or feature deletion.'}
if opened:
 assert len(opened)==3,('Unexpected boundary count',len(opened));a,b=opened[0];c=next(y for x,y in opened if x==b);assert any(x==c and y==a for x,y in opened)
 pa,pb,pc=map(lambda q:V(*q),(a,c,b));normal=(pb-pa).cross(pc-pa);area=normal.Length/2;lengths=[(pa-pb).Length,(pb-pc).Length,(pc-pa).Length];assert area<1e-4 and max(lengths)<1. and min(lengths)<1e-4,(area,lengths)
 d=A.openDocument(str(native));s=d.PendulumFrame.Shape.copy();rotation=A.Rotation(V(*entry['orientation_up']),V(0,0,1));mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.025,AngularDeflection=.12,Relative=False);mesh.transform(A.Placement(V(),rotation).toMatrix());bb=mesh.BoundBox;offset=V(bb.XMin,bb.YMin,bb.ZMin)
 samples=[pa,pb,pc,(pa+pb+pc)/3,(pa+pb)/2,(pb+pc)/2,(pc+pa)/2];distances=[s.distToShape(Part.Vertex(rotation.inverted().multVec(q+offset)))[0]for q in samples];assert max(distances)<.0251,distances
 normal.normalize();facet=struct.pack('<12fH',*normal,*pa,*pb,*pc,0);volume=pa.dot(pb.cross(pc))/6;report['patches'].append({'area_mm2':area,'edge_lengths_mm':lengths,'mesh_vertices_mm':[list(pa),list(pb),list(pc)],'sampled_exact_CAD_surface_distances_mm':distances,'signed_mesh_volume_change_mm3':volume});assert abs(volume)<.001
 file.write_bytes(buf[:80]+struct.pack('<I',n+1)+buf[84:]+facet)
assert sha(native)==nativesha and all(sha(kit/f)==v for f,v in protected.items());entry['sha256']=sha(file);entry['export_seam_repair']='One bounded triangular tessellation seam; see post_export_seam.json';manifest['post_export_entry']='_v8_practical_post_export.py';manifest['post_export_sha256']=sha(__file__);(kit/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');report.update(ready=True,output_mesh_sha256=sha(file),output_facets=n+len(report['patches']),protected_other_meshes_sha256=protected,helper_sha256=sha(__file__),native_unchanged=True);(O/'post_export_seam.json').write_text(json.dumps(report,indent=2)+'\n');print('POST_EXPORT_SEAM',report['ready'],len(report['patches']),report['output_mesh_sha256'],flush=True)
