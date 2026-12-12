"""Measured cleanup-tool approaches for actual integral Frame/cradle layer flags."""
import os,sys,json,hashlib,itertools
from pathlib import Path
import FreeCAD as A,Part,MeshPart
import ballgen8_integral
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_integral_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));layers=json.loads((R/'revision_integral_v8/print_audit/layers.json').read_text());manifest=json.loads((R/'revision_integral_v8/candidate/print_checks/manifest.json').read_text());entries={q['part']:q for q in manifest['parts']}
old=json.loads((R/'revision_layout_v8/evidence/support_access.json').read_text())['rows'];sh={};pairs=[];rows=[]
for name in('PendulumFrame','BatteryCase'):
 shape=d.getObject(name).Shape.copy();sh[name]=shape;row=next(q for q in layers['parts']if q['file'].endswith(name+'.stl'));entry=entries[name];rotation=A.Rotation(V(*entry['orientation_up']),V(0,0,1));mesh=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.025,AngularDeflection=.12,Relative=False);mesh.transform(A.Placement(V(),rotation).toMatrix());bb=mesh.BoundBox;mn=V(bb.XMin,bb.YMin,bb.ZMin)
 assert max(abs(row['bounds_mm'][1][i]-(getattr(bb,('XMax','YMax','ZMax')[i])-getattr(bb,('XMin','YMin','ZMin')[i])))for i in range(3))<.002
 for i,flag in enumerate(row['floating_islands']if name=='PendulumFrame'else row['overhangs_beyond_45_degrees']):
  u0,v0,u1,v1=flag['bounds_xy_mm'];corners=[rotation.inverted().multVec(V(u,v,flag['z_mm'])+mn)for u,v in itertools.product((u0,u1),(v0,v1))];bounds=[[min(q[j]for q in corners),max(q[j]for q in corners)]for j in range(3)]
  center=V((u0+u1)/2,(v0+v1)/2,flag['z_mm']-1.2);origin=rotation.inverted().multVec(center+mn)
  record={'part':name,'flag_type':'floating_island'if name=='PendulumFrame'else'overhang_beyond45','index':i,'layer':flag['layer'],'world_bounds_xyz_mm':bounds,'tool_diameter_mm':1.3,'approach_interface_offset_mm':1.2,'candidates':[]}
  candidates=[]
  if name=='PendulumFrame':
   near=min(old,key=lambda q:sum((sum(q['world_bounds_xyz_mm'][j])/2-sum(bounds[j])/2)**2 for j in range(3)))
   distance=sum((sum(near['world_bounds_xyz_mm'][j])/2-sum(bounds[j])/2)**2 for j in range(3))**.5
   if distance<3.:
    for q in near['clear_routes'][:2]:candidates.append((q['origin_mm'],q['direction'],q['length_mm'],'Prior nearby Frame route checked anew on exact candidate'))
  for direction in[(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,0,0)]:candidates.append((list(origin),direction,180.,'Open exterior approach below sampled unsupported interface'))
  # If the box center lies behind another feature, sample four inner quadrants;
  # every failed approach remains in the report rather than being hidden.
  for fu,fv in((.25,.25),(.25,.75),(.75,.25),(.75,.75)):
   q=rotation.inverted().multVec(V(u0+(u1-u0)*fu,v0+(v1-v0)*fv,flag['z_mm']-1.2)+mn)
   for direction in[(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]:candidates.append((list(q),direction,180.,'Alternate open-edge cleanup approach below same flagged region'))
  if name=='BatteryCase'and i==6:
   for sg in(-1,1):
    assert shape.isInside(V(sg*16.,22.3,-8.385),1e-6,True)
    candidates.append(([sg*16.,23.6,-8.385],[0,0,1],40.,'Individual actual roof-pad center; merged layer bbox spans unrelated central solid roof'))
  for j,(point,direction,length,label)in enumerate(candidates):
   key=f'{name}:{i}:{j}';sh[key]=Part.makeCylinder(.65,length,V(*point),V(*direction));pairs.append((key,name));record['candidates'].append({'key':key,'origin_mm':point,'direction':direction,'length_mm':length,'feature':label})
  rows.append(record)
# Entire front annular cleanup corridor, not merely one point in a flag box.
# Its radial0.1mm inset leaves a broad open region for1.3mm tools at all angles.
outer=Part.makeCylinder(25.4,110.,V(0,17.21,0),V(0,1,0));inner=Part.makeCylinder(13.6,110.4,V(0,17.01,0),V(0,1,0));sh['annularCleanup']=outer.cut(inner);pairs.append(('annularCleanup','PendulumFrame'))
rr=check_pairs(sh,pairs,workers=2);values={a:q.volume for(a,bb),q in zip(pairs,rr)}
for row in rows:
 for q in row['candidates']:q['native_common_mm3']=values[q['key']]
 row['clear_routes']=[q for q in row['candidates']if q['native_common_mm3']<.001];row['ready']=bool(row['clear_routes'])
 if row['part']=='BatteryCase'and row['index']==6:row['ready']=all(any(q['origin_mm'][0]*sg>0 and q['feature'].startswith('Individual actual')for q in row['clear_routes'])for sg in(-1,1))
report={'ready':all(q['ready']for q in rows)and values['annularCleanup']<.001,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'layer_report_sha256':hashlib.sha256((R/'revision_integral_v8/print_audit/layers.json').read_bytes()).hexdigest(),'rows':rows,'front_annular_cleanup_corridor':{'radii_mm':[13.6,25.4],'Y_mm':[17.21,127.21],'actual_Frame_common_mm3':values['annularCleanup'],'support_removal':'All-angular open+Y cleanup corridor, hardware and WS module removed.'},'counts':{n:sum(q['part']==n for q in rows)for n in('PendulumFrame','BatteryCase')},'scope':'Actual1.3mm native cleanup-tool corridors to the sampled Frame floating islands and all cradle overhang interfaces. All failed approaches retained. Supports are external and removed before hardware; geometry does not establish slicer support breakaway or physical tool handling.'}
(O/'integral_support_access.json').write_text(json.dumps(report,indent=2));print('INTEGRAL_SUPPORT_ACCESS',report['ready'],report['counts'],flush=True)
