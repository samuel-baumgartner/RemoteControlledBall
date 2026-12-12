from pathlib import Path
import xml.etree.ElementTree as E,zipfile,numpy as np,json,hashlib,subprocess,os
R=Path(__file__).resolve().parents[1];B=R.parent/'slicer-validation-20261105T214840Z';src=B/'output/PendulumFrame_baseline_DIAGNOSTIC_NOT_FOR_PRINTER.3mf'
with zipfile.ZipFile(src) as z:files={n:z.read(n) for n in z.namelist()}
E.register_namespace('', 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02');E.register_namespace('slic3rpe','http://schemas.slic3r.org/3mf/2017/06');m=E.fromstring(files['3D/3dmodel.model']);ns=m.tag.split('}')[0]+'}';verts=m.find('.//'+ns+'vertices');tris=m.find('.//'+ns+'triangles');xyz=np.array([[float(v.attrib[k]) for k in ['x','y','z']] for v in verts]);mn=xyz.min(0);mx=xyz.max(0);config=E.fromstring(files['Metadata/Slic3r_PE_model.config']);obj=config.find('object');item=m.find('.//'+ns+'item');shift=np.array(list(map(float,item.attrib['transform'].split()))[-3:]);planes=[]
faces=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
for axis in [0,1]:
 for coord in np.arange(np.ceil((mn[axis]+shift[axis])/5)*5,mx[axis]+shift[axis],5):
  lo=mn.copy();hi=mx.copy();lo[axis]=max(mn[axis]+.0001,coord-shift[axis]-1.1);hi[axis]=min(mx[axis]-.0001,coord-shift[axis]+1.1)
  if hi[axis]<=lo[axis]:continue
  pts=[(lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),(hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2]),(lo[0],lo[1],hi[2]),(hi[0],lo[1],hi[2]),(hi[0],hi[1],hi[2]),(lo[0],hi[1],hi[2])];nv=len(verts);nt=len(tris)
  for p in pts:E.SubElement(verts,ns+'vertex',dict(zip(['x','y','z'],map(str,p))))
  for t in faces:E.SubElement(tris,ns+'triangle',{f'v{i+1}':str(nv+v) for i,v in enumerate(t)})
  vol=E.SubElement(obj,'volume',firstid=str(nt),lastid=str(len(tris)-1))
  for k,v in [('name',f'grid-blocker-{axis}-{coord}'),('volume_type','SupportBlocker'),('matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1')]:E.SubElement(vol,'metadata',type='volume',key=k,value=v)
  planes.append(dict(axis=axis,coordinate_gcode=coord,width=2.2))
files['3D/3dmodel.model']=E.tostring(m,encoding='utf-8',xml_declaration=True);files['Metadata/Slic3r_PE_model.config']=E.tostring(config,encoding='utf-8',xml_declaration=True)
p=R/'config/Frame-support-grid2p2.3mf'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in files.items():z.writestr(n,b)
(R/'output/segmentation-wide-planes.json').write_text(json.dumps(dict(planes=planes,unchanged_model_vertices=len(xyz),unchanged_model_triangles=24758,source=str(src),reason='2.2mm blocker channels compensate observed0.328mm deposited encroachment per edge; predicted1.544mm finite clear width for1.3mm tool. Nominal un-supported channel intersection diagonal3.111mm; not a validated production print.'),indent=2))
env=dict(os.environ,HOME=str(R/'home'),XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'home/config'),TMPDIR=str(R/'tmp'));env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
cmd=[str(B/'deps/squashfs-root/AppRun'),'--threads','4','--load',str(R/'config/frame-radius0.ini'),'--center','125,105','--export-gcode','--output',str(R/'output/PendulumFrame_segmented-wide_DIAGNOSTIC.gcode'),str(p)]
with (R/'logs/Frame-segmented-wide-gcode.log').open('w') as f:ret=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT).returncode
(R/'output/segmented-wide-slice.json').write_text(json.dumps(dict(command=cmd,exit=ret),indent=2));print(ret)
