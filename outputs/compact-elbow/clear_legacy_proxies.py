from build_compact_elbow import *
import zipfile,xml.etree.ElementTree as ET
path=ROOT/'Ball_v8_compact_elbows.FCStd';d=A.openDocument(str(path));names=json.loads((ROOT/'metrics.json').read_text())['names'];cleared=[]
for side in names.values():
 for name in side.values():
  o=d.getObject(name)
  if 'Proxy' in o.PropertiesList:o.Proxy=None;cleared.append(name)
d.recompute()
if '--verify-only' not in sys.argv:d.save()
A.closeDocument(d.Name)
root=ET.fromstring(zipfile.ZipFile(path).read('Document.xml'));xmlproof={}
for name in ['GArmR','GArmL']:
 obj=root.find(f"./ObjectData/Object[@name='{name}']")
 proxy=obj.find("./Properties/Property[@name='Proxy']")
 xmlproof[name]=ET.tostring(proxy,encoding='unicode') if proxy is not None else 'Proxy absent'
 assert 'ballgen8_practical' not in xmlproof[name]
d=A.openDocument(str(path));m=d.getObject('Motion');proof=[]
initial={n:d.getObject(n).Shape.Volume for n in ['GArmR','GArmL']}
for vals in [(15,20,-30),(-40,40,35),(0,0,0)]:
 for side in ['r','l']:
  setattr(m,'arm_angle_'+side,vals[0]);setattr(m,'elbow_pitch_'+side,vals[1]);setattr(m,'elbow_fold_'+side,vals[2])
 d.recompute()
 for n,vol in initial.items():
  o=d.getObject(n);assert o.Proxy is None;assert abs(o.Shape.Volume-vol)<1e-6
 proof.append(list(vals))
# Do not save altered visual camera or unrelated files; state reset neutral above.
if '--verify-only' not in sys.argv:d.save()
r={'cleared':cleared,'saved_XML_Proxy_properties':xmlproof,'reopen_controls_tested':proof,'arm_volume_stable':initial,'passed':True}
(ROOT/'validation_persistence.json').write_text(json.dumps(r,indent=2));print(r,flush=True)
