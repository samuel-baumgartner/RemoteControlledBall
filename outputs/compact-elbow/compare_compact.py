from build_compact_elbow import *
scope={}
exec((ROOT/'input/outputs/arm-face-8mm/simple_elbow.py').read_text().split('\ntry:\n    main()')[0],scope)
old=scope['build_joint']();new=parts()
oldvol=sum(old[k].Volume for k in ['arm','link','fore','idler'])
newvol=sum(new[k].Volume for k in ['arm','link','fore','idler','pin1','pin2'])
webs={
'root_outer_fixed_ear':bar(123.6,126.6,H1,H1-14*S,3).common(cheek(123.6,126.6,H1)).Volume,
'distal_inner_ear':bar(104.5,108,H2,H2+14*S,3).common(cheek(104.5,108,H2)).Volume,
'distal_outer_ear':bar(118,121.5,H2,H2+14*S,3).common(cheek(118,121.5,H2)).Volume}
assert min(webs.values())>80
m=json.loads((ROOT/'metrics.json').read_text());m.update(old_plastic_mm3=oldvol,new_plastic_mm3=newvol,plastic_reduction_percent=100*(1-newvol/oldvol),old_physical_parts_per_side=7,new_physical_parts_per_side=12,part_count_note='Old: 4 printed bodies with integral pins + 3 loops. New: 6 printed bodies including separate headed pins + 2 metal cotters + 1 M3 collar screw + 3 loops; drive endpoints excluded on both. Five more serviceable parts; no fewer-parts claim.',cheek_web_overlap_mm3=webs,ear_width_mm=6,rail_axial_thickness_mm=2.8,rail_planar_width_mm=5)
(ROOT/'metrics.json').write_text(json.dumps(m,indent=2));print(json.dumps(m,indent=2))
