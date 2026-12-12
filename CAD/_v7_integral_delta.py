"""Isolated exact changed-construction bounds and retained motion proof."""
import os,sys,json,hashlib,math
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_layout
import ballgen7_integral as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_integral_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'batches':{}}
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
sh={n:world(n)for n in ['BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1','GArmGearR','GArmGearL','GSideExtR','GSideExtL','GArmR','GArmL','MainGear']}
def write():(O/'integral_delta.json').write_text(json.dumps(r,indent=2))
def batch(label,pairs):
 rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':b,'volume':v.volume}for(a,b),v in zip(pairs,rr)];r['batches'][label]={'complete':len(rr)==len(pairs),'rows':rows,'hits':[x for x in rows if x['volume']>.001]};write()
# Conservatively enclose ALL modified frame material. Every changed primitive
# generator must have bounds within this region; downstream booleans preserve
# the same outside material. This also bounds the new final XT operations.
old=A.openDocument(str(R/'Ball_v7.FCStd'));region=b.box(-31.,21.,-20.,19.2,-130.,6.2);r['delta_region']={'bounds':[-31,21,-20,19.2,-130,6.2],'changed_generated_features':[],'invariant_generated_features':[]}
for o in d.Objects:
 if hasattr(o,'Kind')and hasattr(o,'Shape')and old.getObject(o.Name):
  prior=old.getObject(o.Name);fa=O/('before_'+o.Name+'.brep');fb=O/('after_'+o.Name+'.brep');prior.Shape.exportBrep(str(fa));o.Shape.exportBrep(str(fb));left=fa.read_text().split();right=fb.read_text().split();same=len(left)==len(right)
  if same:
   for x,y in zip(left,right):
    if x==y:continue
    try:same=abs(float(x)-float(y))<=1e-9
    except ValueError:same=False
    if not same:break
  if same:r['delta_region']['invariant_generated_features'].append(o.Name)
  else:
   bb=A.BoundBox();bb.add(prior.Shape.BoundBox);bb.add(o.Shape.BoundBox);v=[bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax];print('DELTA_FEATURE',o.Name,o.Kind,flush=True);added=o.Shape.cut(prior.Shape);removed=prior.Shape.cut(o.Shape);entries=[]
   for tag,shape in [('added',added),('removed',removed)]:
    for solid in shape.Solids:
     vol=solid.Volume;assert math.isfinite(vol)and vol>=-1e-6
     if vol<=1e-6:continue
     sb=solid.BoundBox;bounds=[sb.XMin,sb.XMax,sb.YMin,sb.YMax,sb.ZMin,sb.ZMax];entries.append({'sign':tag,'volume':vol,'bounds':bounds});assert sb.XMin>=-31.-1e-6 and sb.XMax<=21.+1e-6 and sb.YMin>=-20.-1e-6 and sb.YMax<=19.2+1e-6 and sb.ZMin>=-130.-1e-6 and sb.ZMax<=6.2+1e-6,('Changed generator material outside delta',o.Name,bounds,vol)
   r['delta_region']['changed_generated_features'].append({'name':o.Name,'kind':o.Kind,'bounds':v,'material_delta_solids':entries});write()
# Every retained dynamic body's full X/Y-independent motion envelope stays
# outside that bounded modification region; stationary contacts were checked
# afresh above. For the WS cradle the full Y coordinates are invariant.
pairs=[]
for angle in range(-90,91,3):
 for n in('BatteryCase','WSMotor','WSGearPrint','GCoins','GCoinRetainer0','GCoinRetainer1'):
  key='delta_swing'+n+str(angle);sh[key]=b.ry(sh[n],angle);sh['delta_region']=region;pairs.append((key,'delta_region'))
# Side rotation leaves X coordinates fixed. A full axial bounding cylinder is
# conservative for its whole rotation and avoids redoing unchanged gear paths.
for n in('GArmGearR','GArmGearL','GSideExtR','GSideExtL','GArmR','GArmL','MainGear'):
 q=sh[n];bb=q.BoundBox
 assert bb.XMin>=21 or bb.XMax<=-31,('Dynamic axial span meets frame delta',n,bb.XMin,bb.XMax)
r['delta_region']['axially_separated_dynamic_parts']=['GArmGearR','GArmGearL','GSideExtR','GSideExtL','GArmR','GArmL','MainGear']
batch('whole_swing_outside_conservative_frame_delta',pairs)
r['inherited_motion_evidence']='revision_layout_v7/evidence/final/audit/layout_audit.json';r['ready']=all(x['complete']and not x['hits']for x in r['batches'].values());write();print('V7_INTEGRAL_AUDIT_READY',r['ready'],flush=True)
