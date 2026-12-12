from build_compact_elbow import *
d=A.openDocument(str(ROOT/'Ball_v8_compact_elbows.FCStd'));p=parts();names=json.loads((ROOT/'metrics.json').read_text())['names']
for side in ['R','L']:
 for k in ['arm','clamp','clip1','clip2']:
  q=p[k] if side=='R' else p[k].mirror(V(),V(1,0,0))
  assert q.isValid() and len(q.Solids)==1
  name=names[side].get(k,'Compact_'+k+'_'+side)
  o=d.getObject(name) or d.addObject('Part::Feature',name);o.Shape=q;o.setExpression('Placement',expressions(side)[k]);names[side][k]=name
 o=d.getObject(names[side]['idler']);o.setExpression('Placement',expressions(side)['idler'])
d.recompute();d.save()
met=json.loads((ROOT/'metrics.json').read_text());met['names']=names;met['new_physical_parts_per_side']=12;met['new_plastic_mm3']=sum(p[k].Volume for k in ['arm','link','fore','idler','pin1','pin2']);met['plastic_reduction_percent']=100*(1-met['new_plastic_mm3']/met['old_plastic_mm3']);met['part_count_note']+=' Final fitted collar adds one M3 screw per side (12 total).';(ROOT/'metrics.json').write_text(json.dumps(met,indent=2))
print('Final formed-wire keeper and coupled idler expressions saved')
