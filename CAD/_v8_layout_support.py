"""Actual support-pick routes to every floating region of the exact Frame."""
import os,sys,json,hashlib,itertools
from pathlib import Path
import FreeCAD as A,Part,MeshPart
import ballgen8_layout
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));frame=d.PendulumFrame.Shape.copy();layers=json.loads((R/'revision_layout_v8/print_audit/layers.json').read_text());row=next(x for x in layers['parts']if x['file'].endswith('PendulumFrame.stl'))
rotation=A.Rotation(V(1,0,0),V(0,0,1));mesh=MeshPart.meshFromShape(Shape=frame,LinearDeflection=.025,AngularDeflection=.12,Relative=False);mesh.transform(A.Placement(V(),rotation).toMatrix());bb=mesh.BoundBox;mn=V(bb.XMin,bb.YMin,bb.ZMin)
assert abs(row['bounds_mm'][1][2]-(bb.ZMax-bb.ZMin))<.001
old=json.loads((R/'revision_simple_v8/final_validation/support_access.json').read_text())['rows'];sh={'frame':frame};pairs=[];rows=[]
for i,flag in enumerate(row['floating_islands']):
 a,b,c,e=flag['bounds_xy_mm'];corners=[rotation.inverted().multVec(V(u,v,flag['z_mm'])+mn)for u,v in itertools.product((a,c),(b,e))]
 bounds=[[min(q[j]for q in corners),max(q[j]for q in corners)]for j in range(3)];x=bounds[0][0];y=sum(bounds[1])/2;z=sum(bounds[2])/2
 entry={'index':i,'layer':flag['layer'],'world_bounds_xyz_mm':bounds,'tool_diameter_mm':1.3,'candidates':[]};candidates=[]
 nearest=min(old,key=lambda r:sum((sum(r['world_bounds_xyz_mm'][j])/2-sum(bounds[j])/2)**2 for j in range(3)))
 distance=sum((sum(nearest['world_bounds_xyz_mm'][j])/2-sum(bounds[j])/2)**2 for j in range(3))**.5
 if distance<3.:
  for cc in nearest['clear_routes'][:2]:candidates.append((cc['origin_mm'],cc['direction'],cc['length_mm'],'Prior nearby route measured anew on exact newFrame'))
 for direction in[(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,0,0)]:candidates.append(([x-1.2,y,z],direction,180.,'Exterior approach1.2mm below first unsupported layer'))
 for k,(origin,direction,length,label)in enumerate(candidates):
  key=f'{i}:{k}';sh[key]=Part.makeCylinder(.65,length,V(*origin),V(*direction));pairs.append((key,'frame'));entry['candidates'].append({'key':key,'origin_mm':origin,'direction':direction,'length_mm':length,'feature':label})
 rows.append(entry)
results=check_pairs(sh,pairs,workers=3);vol={a:r.volume for(a,b),r in zip(pairs,results)}
for entry in rows:
 for cc in entry['candidates']:cc['frame_common_mm3']=vol[cc['key']]
 entry['clear_routes']=[cc for cc in entry['candidates']if cc['frame_common_mm3']<.001];entry['ready']=bool(entry['clear_routes'])
report={'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'frame_mesh_sha256':row['sha256'],'rows':rows,'count':len(rows),'rotated_mesh_min_xyz_mm':list(mn),'ready':all(r['ready']for r in rows),'scope':'Actual1.3mm finite manufacturing-tool corridors below all sampled floating Frame regions. Every layer/overhang flag retained. Loose parts require exposed cleanup as described in kit guide.'}
(O/'support_access.json').write_text(json.dumps(report,indent=2));print('SUPPORT_ROUTES',report['ready'],len(rows),flush=True)
