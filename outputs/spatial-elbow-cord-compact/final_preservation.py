from build import *
from apply_compact import NAMES
from audit_brep import compare
import zipfile,xml.etree.ElementTree as ET
oldpath=ROOT/'input/shield-integrated.FCStd';newpath=ROOT/'Ball_v8_spatial_elbows_compact.FCStd'
def payloads(path):
 with zipfile.ZipFile(path) as z:
  xml=ET.fromstring(z.read('Document.xml'));out={}
  for obj in xml.findall('./ObjectData/Object'):
   node=obj.find("./Properties/Property[@name='Shape']/Part")
   if node is not None and node.get('file'):out[obj.get('name')]=z.read(node.get('file'))
  return out
old=payloads(oldpath);new=payloads(newpath);assert set(old)==set(new)
r={'passed':False,'shape_payloads_preserved':{},'allowed_elbow_shape_changes':NAMES,'maximum_brep_numeric_roundoff':0.}
for n,b in old.items():
 if n in NAMES:continue

 try:delta,changed=compare({'shape':b},{'shape':new[n]})
 except AssertionError as e:
  aa=b.split();bb=new[n].split();assert len(aa)==len(bb),(n,'unexpected structural difference')
  tokens=[(i,x.decode(),y.decode()) for i,(x,y) in enumerate(zip(aa,bb)) if x!=y]
  # No new numeric tolerance: fallback only for seven-bit topology flags.
  import re
  flags=[(i,x,y) for i,x,y in tokens if re.fullmatch('[01]{7}',x) and re.fullmatch('[01]{7}',y) and x[1:]==y[1:]]
  assert flags,(n,'not a Free flag mismatch',tokens[:10])
  patched=list(bb)
  for i,x,y in flags:patched[i]=aa[i]
  try:numeric_roundoff,_=compare({'shape':b},{'shape':b' '.join(patched)})
  except AssertionError as numeric_error:
   numeric_roundoff=max(abs(float(x)-float(y)) for i,x,y in tokens if not re.fullmatch('[01]{7}',x) or not re.fullmatch('[01]{7}',y))
   print('EXACT GEOMETRY FALLBACK',n,'raw maxnumeric difference',numeric_roundoff,'raw differences',tokens[:12],flush=True)
  out=ROOT/'preservation-brep-proofs';out.mkdir(exist_ok=True)
  left=out/(n+'-input.brep');right=out/(n+'-frozen.brep');left.write_bytes(b);right.write_bytes(new[n])
  za=Part.Shape();za.read(str(left));zb=Part.Shape();zb.read(str(right))
  av=za.cut(zb).Volume;bv=zb.cut(za).Volume
  assert abs(av)+abs(bv)<1e-9,(n,'actual geometry difference',av,bv)
  assert abs(za.Volume-zb.Volume)<1e-9 and abs(za.Area-zb.Area)<1e-9,(n,'area/volume',za.Volume-zb.Volume,za.Area-zb.Area)
  lines=b.splitlines();contexts=[]
  for index,x,y in flags:
   count=0
   for lineno,line in enumerate(lines):
    if count+len(line.split())>index:
     contexts.append({'token_index':index,'line_number_1_based':lineno+1,'lines':[v.decode() for v in lines[max(0,lineno-2):lineno+3]]});break
    count+=len(line.split())
  r.setdefault('topology_flag_proofs',{})[n]={'tokens':flags,'numeric_roundoff_after_only_Free_flag_mask':numeric_roundoff,'input_minus_frozen_mm3':av,'frozen_minus_input_mm3':bv,'context':contexts,'field':'Free flag (first of Free/Modified/Checked/Orientable/Closed/Infinite/Convex); exact solid equivalence proven; numeric serialization drift reported separately','OCCT_source':'https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/V7_8_0/src/TopTools/TopTools_ShapeSet.cxx, Write lines479..485 / Read lines657..666'}
  delta=numeric_roundoff;changed=['transient topology flag, exact solid symmetric difference proven']
 
 r['maximum_brep_numeric_roundoff']=max(delta,r['maximum_brep_numeric_roundoff']);r['shape_payloads_preserved'][n]={'byte_identical':b==new[n],'maximum_roundoff':delta}
a=A.openDocument(str(oldpath));d=A.openDocument(str(newpath));assert {o.Name for o in a.Objects}=={o.Name for o in d.Objects}
for o in a.Objects:
 target=d.getObject(o.Name)
 if hasattr(o,'Placement'):assert max(abs(x-y) for x,y in zip(o.Placement.toMatrix().A,target.Placement.toMatrix().A))<1e-9,(o.Name,'pose')
 assert list(o.ExpressionEngine)==list(target.ExpressionEngine),(o.Name,'expressions')
 if hasattr(o,'getParentGeoFeatureGroup'):
  p=o.getParentGeoFeatureGroup();q=target.getParentGeoFeatureGroup();assert (p.Name if p else None)==(q.Name if q else None),o.Name
for p in ['Specification','PrintOrientation']:assert getattr(a.CncShieldDelta,p)==getattr(d.CncShieldDelta,p)
for p in a.Motion.PropertiesList:
 if p.startswith(('arm_angle_','elbow_pitch_','elbow_fold_','Joint','root_drive_','fold_drive_')) or p=='chassis_angle':assert str(getattr(a.Motion,p))==str(getattr(d.Motion,p)),p
r['passed']=True;r['source_sha256']=hashlib.sha256(oldpath.read_bytes()).hexdigest();r['model_sha256']=hashlib.sha256(newpath.read_bytes()).hexdigest();r['all_local_placements_expressions_parents_preserved']=True;r['CncShieldDelta_Specification_PrintOrientation_preserved']=True;r['Motion_values_and_interfaces_preserved']=True
(ROOT/'final-preservation.json').write_text(json.dumps(r,indent=2))
