from build import *
r={}
for label,path in [('baseline',ROOT.parent/'spatial-elbow-cord/Ball_v8_spatial_elbows.FCStd'),('compact',ROOT/'Ball_v8_spatial_elbows_compact.FCStd')]:
 d=A.openDocument(str(path));m=d.Motion;k=json.loads((ROOT/('kinematics.json')).read_text());objects={n:(neutral(d.getObject(n)),fr) for fr,ns in k['groups']['R'].items() for n in ns if n not in ['Cord_root_output_R','Cord_fold_output_R']};objects['GArmR']=(neutral(d.GArmR),'shoulder')
 out={};bb=A.BoundBox();plastic=sum(z.Volume for n,(z,fr) in objects.items() if n in ['GArmR','GArmLinkR','Compact_fore_R'] or getattr(d.getObject(n),'DriveRole','') in ['coupler','printed','pulley'])
 for z,fr in objects.values():bb.add(z.BoundBox)
 out['neutral']={'x':[bb.XMin,bb.XMax],'xyz_size':[bb.XLength,bb.YLength,bb.ZLength]};out['right_plastic_mm3']=plastic
 bb=A.BoundBox()
 for q in range(0,51,5):
  for f in range(-35,36,5):
   trs={'shoulder':A.Placement(),'root':rt(H,S,q),'fore':rt(H,S,q)*rt(J,X,f),'drive_root':rt(V(),X,-RR/RM*q),'drive_fold':rt(V(),X,RF/MF*f)}
   for z,fr in objects.values():
    c=z.copy(False);c.Placement=trs[fr];bb.add(c.BoundBox)
 out['swept_grid']={'x':[bb.XMin,bb.XMax],'xyz_size':[bb.XLength,bb.YLength,bb.ZLength],'grid':'root0..50/fold-35..35 at5deg; all external hardware/support/cord envelopes, output rotors inside original motor excluded identically'};r[label]=out;A.closeDocument(d.Name)
r['axial_reduction_percent']=100*(1-r['compact']['neutral']['xyz_size'][0]/r['baseline']['neutral']['xyz_size'][0]);r['plastic_reduction_percent']=100*(1-r['compact']['right_plastic_mm3']/r['baseline']['right_plastic_mm3']);(ROOT/'envelope-comparison.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
