"""Independent real-frame/stock-hardware cable access probe; no model recompute."""
import hashlib,json,os,sys
from pathlib import Path
import FreeCAD as App
import Part
import ballgen8_functional as bg

ROOT=Path(__file__).parent;OUT=Path(os.environ['REMOTE_OUTPUT_DIR'])
sys.path.insert(0,str(ROOT/'tools'))
from v8_winder_candidate import winder_parts,cable_envelopes,box
from parallel_collision import check_pairs
d=App.openDocument(str(ROOT/'Ball_v8.FCStd'));p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
hardware=['MainMotor','SideMotorR','SideMotorL','WSMotor','Battery','GBoard_cnc','GBoard_steck','GBoard_stepdown','GXT60','GSwitchHolderA','GSwitchHolderB','CapR','CapL','MainGear','GArmGearR','GArmGearL','GArmPinionR','GArmPinionL']
shapes={n:world(d.getObject(n)) for n in hardware+['ShellRightJ','ShellLeftJ','PendulumFrame']}
# Simulate replacing only the obsolete upper flares. The structural pedestal
# below the new winding floor remains; do not carve arbitrary frame roots away.
old_upper=bg.cable_winders(p).common(box(-120,120,-120,120,44.5,130))
shapes['frame_without_old_roofs']=shapes['PendulumFrame'].cut(old_upper)
rows=[];pairs=[]
groups=[]
for side_x in (48.1,52.,54.):
 keys=[]
 for name,shape,spec in winder_parts(p,side_x=side_x):
  key=name+'@'+str(side_x);shapes[key]=shape
  keys.append(key)
  wire,entry=cable_envelopes(spec,max(2.,p.wire_diameter));shapes[key+'_wire']=wire;shapes[key+'_entry']=entry
  rows.append({'name':key,'spec':spec,'valid':shape.isValid(),'solids':len(shape.Solids),'root_mm3':shape.common(shapes['frame_without_old_roofs']).Volume,
               'main_refs':bg.frame_refs(p)})
  shape.exportBrep(str(OUT/(key.replace('@','_')+'.brep')))
  pairs += [(key,n) for n in hardware+['ShellRightJ','ShellLeftJ']]
  pairs += [(key+'_wire',n) for n in hardware+['ShellRightJ','ShellLeftJ']]
  pairs += [(key+'_entry',n) for n in hardware+['frame_without_old_roofs']]
 groups.append(keys)
for keys in groups:
 for key in keys:
  for other in keys:
   if key!=other:pairs += [(key+'_wire',other),(key+'_entry',other)]
results=check_pairs(shapes,pairs,workers=4)
hits=[{'pair':pair,'volume':r.volume,'bounds':r.bounds} for pair,r in zip(pairs,results) if r.volume>.01]
report={'input_sha256':hashlib.sha256((ROOT/'Ball_v8.FCStd').read_bytes()).hexdigest(),'rows':rows,'pairs':len(pairs),'hits':hits}
(OUT/'v8_winder_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
