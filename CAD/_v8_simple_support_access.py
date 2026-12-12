"""Actual1.3mm support-pick routes to all floating Frame regions in bed STL."""
import os,sys,json,hashlib,itertools
from pathlib import Path
import FreeCAD as A,Part,MeshPart
import ballgen8_simple
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
src=R/'revision_simple_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));frame=d.PendulumFrame.Shape.copy();layers=json.loads((R/'revision_simple_v8/print_audit/layers.json').read_text());row=next(x for x in layers['parts']if x['file'].endswith('PendulumFrame.stl'))
rotation=A.Rotation(A.Vector(1,0,0),A.Vector(0,0,1));mesh=MeshPart.meshFromShape(Shape=frame,LinearDeflection=.025,AngularDeflection=.12,Relative=False);mesh.transform(A.Placement(A.Vector(),rotation).toMatrix());bb=mesh.BoundBox;mn=A.Vector(bb.XMin,bb.YMin,bb.ZMin)
assert abs((row['bounds_mm'][1][2])-(bb.ZMax-bb.ZMin))<.001
old=json.loads((R/'screwfree_v8/support_review.json').read_text())['frame_island_removal_routes'];sh={'frame':frame};pairs=[];rows=[]
for i,flag in enumerate(row['floating_islands']):
 a,b,c,e=flag['bounds_xy_mm'];corners=[rotation.inverted().multVec(A.Vector(u,v,flag['z_mm'])+mn)for u,v in itertools.product((a,c),(b,e))]
 bounds=[[min(q[j]for q in corners),max(q[j]for q in corners)]for j in range(3)];x=bounds[0][0];y=sum(bounds[1])/2;z=sum(bounds[2])/2
 entry={'index':i,'layer':flag['layer'],'world_bounds_xyz_mm':bounds,'tool_diameter_mm':1.3,'candidates':[]}
 # Retain earlier named manufacturing routes when their actual supported
 # region matches; all are checked anew against the exact revised frame.
 nearest=min(old,key=lambda rr:sum(((sum(rr['world_bounds_xyz_mm'][j])/2)-(sum(bounds[j])/2))**2 for j in range(3)))
 distance=sum(((sum(nearest['world_bounds_xyz_mm'][j])/2)-(sum(bounds[j])/2))**2 for j in range(3))**.5
 candidates=[]
 if distance<2.5:candidates.append((nearest['cleanup_pick_origin_mm'],nearest['cleanup_direction'],nearest['cleanup_length_mm'],'Existing named route rechecked: '+nearest['feature']))
 # Point lies1.2mm below the first unsupported layer in print direction.
 # All six external approaches are finite tools, not an erased blocker.
 for direction in [(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,0,0)]:
  candidates.append(([x-1.2,y,z],direction,180.,'Exterior approach below reported support region'))
 for k,(origin,direction,length,label)in enumerate(candidates):
  key=f'{i}:{k}';sh[key]=Part.makeCylinder(.65,length,A.Vector(*origin),A.Vector(*direction));pairs.append((key,'frame'));entry['candidates'].append({'key':key,'origin_mm':origin,'direction':direction,'length_mm':length,'feature':label})
 rows.append(entry)
results=check_pairs(sh,pairs,workers=4);volumes={a:v.volume for(a,b),v in zip(pairs,results)}
for entry in rows:
 for c in entry['candidates']:c['frame_common_mm3']=volumes[c['key']]
 entry['clear_routes']=[c for c in entry['candidates']if c['frame_common_mm3']<.001]
 entry['ready']=bool(entry['clear_routes'])
report={'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'frame_mesh_sha256':row['sha256'],'rows':rows,'count':len(rows),'rotated_mesh_min_xyz_mm':list(mn),'ready':len(rows)==len(row['floating_islands'])and all(r['ready']for r in rows),'scope':'Actual1.3mm external manufacturing-tool corridors to the sampled unsupported Frame regions; loose nonframe parts reviewed separately.'}
(O/'support_access.json').write_text(json.dumps(report,indent=2));print('SUPPORT_ROUTES',report['ready'],len(rows),flush=True)
