"""Motor-only local delta. No input overwrite; apply(document) for parent merge."""
import FreeCAD as A,Part,sys,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'cnc-shield-spacing'))
from preservation import snapshot,compare
V=A.Vector
SPEC='motor-positive-snap-v1'
MOTORS=['MainMotor','WSMotor','SideMotorR','SideMotorL']
def box(a,b,c,d,e,f):return Part.makeBox(b-a,d-c,f-e,V(a,c,e))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s
def tx(s,p):
 s=s.copy();s.Placement=p*s.Placement;return s
def systems(d):
 main=d.MainMotor.Placement*A.Placement(V(-.197931598903462,-40,0),A.Rotation())
 return {'MainMotor':main,'WSMotor':A.Placement(V(0,39.25,-33),A.Rotation(V(0,0,1),90)),
 'SideMotorR':A.Placement(V(25.75,-24.08870182891889,-26.75321371718619),A.Rotation()),
 'SideMotorL':A.Placement(V(-25.75,-24.08870182891889,-26.75321371718619),A.Rotation(V(0,0,1),180))}
def cradle(main=False):
 # U axial, V lateral, W extraction. Rigid walls carry torque, tongues only capture W.
 outer=box(-21.6,21.6,-23,23,-23,19)
 inner=box(-20,20,-21.4,21.4,-21.4,40)
 shape=outer.cut(inner)
 # Open shaft/boss slot, leaves rigid front cheeks.
 shape=shape.cut(box(19.9,23,-11.3,11.3,-11.3,40))
 # Actual connector plus a 0.5mm envelope; open on the correct face.
 if main:pass # connector emerges through open insertion mouth
 else:shape=shape.cut(box(-20.3,-9.8,-8.6,8.6,-35,-20.9))
 beams=[];slots=[]
 for sg in [-1,1]:
  # Beam at front half of body, away from all rear connectors, 30.6mm active length.
  slot=box(1,11,21.35,26,-10,25)
  beam=box(2,10,21.4,22.6,-11,22.6)
  # Hook on top face with 0.25 gap, 0.95 nominal lateral engagement.
  pts=[V(2,21.4,21.4),V(2,20.2,21.4),V(2,20.2,21.9),V(2,21.4,23.1)]
  hook=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(8,0,0))
  beam=beam.fuse(hook)
  if sg<0:
   slot=slot.mirror(V(),V(0,1,0));beam=beam.mirror(V(),V(0,1,0))
  slots.append(slot);beams.append(beam)
 for s in slots:shape=shape.cut(s)
 shape=shape.multiFuse(beams).removeSplitter()
 assert shape.isValid() and len(shape.Solids)==1
 return shape,slots,beams

def apply(d):
 if d.getObject('MotorClipDelta'):
  assert d.MotorClipDelta.Label==SPEC
  return {'already_applied':True}
 assert d.getObject('CncShieldDelta'),'Shield integrated baseline required'
 before=snapshot(d);orig=world(d.PendulumFrame);case=world(d.BatteryCase)
 protected=[]
 for i in [1,2,3]:
  s=Part.Shape();s.importBrep(str(ROOT.parent/'cnc-shield-spacing'/f'mount-domain-{i}.brep'));protected.append(s)
 protection=Part.makeCompound(protected)
 frames={'PendulumFrame':orig,'BatteryCase':case};domains={};report={}
 for m,p in systems(d).items():
  if m!='MainMotor':
   report[m]={'target':'BatteryCase' if m=='WSMotor' else 'GArmLid'+m[-1], 'status':'existing connected cradle and snap lid retained; validation required'};continue
  mount,slots,beams=cradle(m=='MainMotor');mount=tx(mount,p)
  # Restrict rebuild to close motor cradle domain; preserve all shield mounting material.
  domain=tx(box(-21.7,21.7,-26,26,-23.1,25.1),p).cut(protection)
  target='BatteryCase' if m=='WSMotor' else 'PendulumFrame'
  old=frames[target]
  pocket=tx(box(-20,20,-21.4,21.4,-21.4,25),p).cut(protection)
  new=old.cut(pocket)
  for slot in slots:new=new.cut(tx(slot,p).cut(protection))
  for side in ['SideMotorR','SideMotorL']:
   bb=world(d.getObject(side)).BoundBox
   keep=box(bb.XMin-.3,bb.XMax+.3,bb.YMin-.3,bb.YMax+.3,bb.ZMin-.3,bb.ZMax+.3)
   mount=mount.cut(keep)
  new=new.fuse(mount.cut(protection)).removeSplitter()
  print(m,'solids',len(new.Solids),'valid',new.isValid(),flush=True)
  assert new.isValid() and len(new.Solids)==1,(m,'disconnected mount',len(new.Solids))
  frames[target]=new;domains[m]=domain
  domain.exportBrep(str(ROOT/(m+'-edit-domain.brep')))
  tx(mount,p.inverse()).exportBrep(str(ROOT/(m+'-local-mount.brep')))
  for i,b in enumerate(beams):tx(b,p).exportBrep(str(ROOT/(m+f'-tongue-{i}.brep')))
  report[m]={'target':target,'axes_placement':list(p.toMatrix().A),'nominal_translation_play_mm':.5,'lateral_hook_engagement_mm':.95,'spring_mm':[32.4,1.2,8],'release_travel_mm':1.5,'nominal_strain':1.5*1.2*1.5/(32.4**2)}
 # Side motors load from below: clear the complete body/connector and shaft path,
 # keeping the pole bearing interfaces at radius <15mm untouched.
 for sign in [1,-1]:
  m='SideMotorR' if sign>0 else 'SideMotorL'
  p=A.Placement(V(sign*25.75,-24.08870182891889,-26.75321371718619),A.Rotation(V(sign,0,0),V(0,-sign,0),V(0,0,-1),'ZXY'))
  cut=box(-20.05,20.05,-21.45,21.45,-21.45,100).fuse(box(19.45,43.55,-2.8,2.8,-2.8,100))
  beams=[];slots=[]
  for sg in [-1,1]:
   slot=box(1,11,21.35,30,-17,25)
   beam=box(2,10,21.45,22.65,-19,22.5)
   pts=[V(2,21.45,21.4),V(2,16,21.4),V(2,16,21.9),V(2,21.45,27.35)]
   hook=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(8,0,0))
   beam=beam.fuse(hook)
   if sg<0:slot=slot.mirror(V(),V(0,1,0));beam=beam.mirror(V(),V(0,1,0))
   slots.append(slot);beams.append(beam)
  domain=tx(Part.makeCompound([cut]+slots+beams),p)
  assert domain.common(protection).Volume<1e-6,(m,'shield protection')
  old=frames['PendulumFrame'];new=old.cut(tx(cut,p))
  for slot in slots:new=new.cut(tx(slot,p))
  new=new.multiFuse([tx(b,p) for b in beams]).removeSplitter()
  assert new.isValid() and len(new.Solids)==1,(m,'bottom clip connectivity',len(new.Solids))
  frames['PendulumFrame']=new;domains[m]=domain
  domain.exportBrep(str(ROOT/(m+'-edit-domain.brep')))
  for i,b in enumerate(beams):tx(b,p).exportBrep(str(ROOT/(m+f'-tongue-{i}.brep')))
  report[m]={'target':'PendulumFrame','extraction':'global -Z','spring_mm':[38.4,1.2,8],'release_travel_mm':5.7,'hook_overlap_on_flat_bottom_mm':.65,'estimated_strain':1.5*1.2*5.7/38.4**2,'axes_placement':list(p.toMatrix().A)}
 # Remove only the proven main-motor interference from side lids, including 0.3mm assembly clearance.
 main=tx(box(-20.05,20.05,-21.45,21.45,-21.45,21.45),systems(d)['MainMotor'])
 for n in ['GArmLidR','GArmLidL']:
  old=world(d.getObject(n));new=old.cut(main).cut(frames['PendulumFrame'].cut(orig)).removeSplitter()
  assert new.isValid() and len(new.Solids)==1
  frames[n]=new;domains[n]=main.fuse(frames['PendulumFrame'].cut(orig));domains[n].exportBrep(str(ROOT/(n+'-edit-domain.brep')))
 for n,s in frames.items():
  o=d.getObject(n);s=tx(s,o.getGlobalPlacement().inverse());s.Placement=o.Placement;o.Shape=s;o.recompute()
 marker=d.addObject('App::FeaturePython','MotorClipDelta');marker.Label=SPEC
 allowed={(n,'Shape') for n in frames}
 errors=compare(d,before,allowed);assert not errors,errors
 # Certify every removed/added point is in motor-specific edit domains and zero shield material removed.
 all_domains=Part.makeCompound(list(domains.values()))
 for n,old in [('PendulumFrame',orig),('BatteryCase',case)]:
  new=world(d.getObject(n));removed=old.cut(new);added=new.cut(old)
  outside=[0 if s.Volume<1e-8 else s.cut(all_domains).Volume for s in [removed,added]]
  assert max(abs(v) for v in outside)<1e-5,(n,outside)
  assert removed.Volume<1e-8 or removed.common(protection).Volume<1e-5
 report.update(allowed_changes=sorted([list(x) for x in allowed]),preserved_objects=len(before),already_applied=False)
 return report
if __name__=='__main__':
 src=Path(sys.argv[1]).resolve();dest=ROOT/'Ball_v8_spatial_elbows_connected.FCStd'
 assert src!=dest
 d=A.openDocument(str(src));r=apply(d);d.saveAs(str(dest));A.closeDocument(d.Name)
 r.update(input=str(src),input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
 (ROOT/'application.json').write_text(json.dumps(r,indent=2))
