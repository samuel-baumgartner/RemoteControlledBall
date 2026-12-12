from build import *
from parallel_collision import check_pairs
D=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));k=json.loads((ROOT/'kinematics.json').read_text());shapes={};pairs=[];details=[]
seen=set()
for side in ['R','L']:
 for aa in k['anchors']:
  n=aa['name']
  if (side,n) in seen:continue
  seen.add((side,n));fr=aa['frame'];c=V(*aa['center']);rad=V(*aa['radial']);r=aa['radius']
  host='GArmLink'+side if fr=='root' else 'Compact_fore_'+side if fr=='fore' else 'Cord_root_extension_'+side if fr=='drive_root' else 'Cord_fold_extension_'+side
  head=disk(1.9,c,rad,r+3.74,r+5.74);tool=disk(1,c,rad,r+5.74,r+40)
  if side=='L':head=mirror(head);tool=mirror(tool)
  shapes[host]=neutral(D.getObject(host))
  for key,z in [('head',head),('tool',tool)]:
   label=n+'_'+side+'_'+key;shapes[label]=z;pairs.append((host,label));details.append({'host':host,'anchor':n,'test':key,'allowed_shank':'D2 cylinder, radial r+0.74..r+3.74 only','head':'D3.8/H2 ISO4762 M2x3','tool':'D2 conservative straight insertion envelope around 1.5AF hex key'})
result=check_pairs(shapes,pairs,workers=8,log=lambda x:print(x,flush=True))
report={'passed':True,'checks':[]}
for d,r in zip(details,result):
 d['unintended_overlap_mm3']=r.volume;report['checks'].append(d)
 if r.volume>1e-5:report['passed']=False
(ROOT/'fastener-clearance.json').write_text(json.dumps(report,indent=2));assert report['passed'],[a for a in report['checks'] if a['unintended_overlap_mm3']>1e-5]
