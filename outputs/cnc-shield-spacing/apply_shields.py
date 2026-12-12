"""Idempotent shield-only delta. Run with run.sh; never mutates input FCStd."""
import os,sys,json,hashlib,math,itertools
from pathlib import Path
import FreeCAD as A,Part
from preservation import snapshot,compare
V=A.Vector
ROOT=Path(__file__).resolve().parent
SPEC='cnc-independent-clips-v1'
def box(x0,x1,y0,y1,z0,z1):return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement();return s

def cradle():
 # Local board coordinates: U69, V54, component normal +W. Print backing face down.
 base=box(-37.7,37.7,-27.3,27.3,-2.2,0)
 bits=[base]
 for sign in [-1,1]:
  # Flat, in-plane 20 x1.2 x2.2 spring, surrounded by open through slots.
  slot=box(34.8,37.7,-11,11,-2.3,.1)
  beam=box(35.3,36.5,-10,12,-2.2,0)
  upright=box(35.3,36.5,-10,-6,0,12.3)
  # 45-degree supported hook: no floating cone/wedge.
  pts=[V(35.3,-10,10.1),V(33.9,-10,11.5),V(33.9,-10,12.3),V(35.3,-10,12.3)]
  hook=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,4,0))
  if sign<0:
   slot=slot.mirror(V(),V(1,0,0));beam=beam.mirror(V(),V(1,0,0));upright=upright.mirror(V(),V(1,0,0));hook=hook.mirror(V(),V(1,0,0))
  bits[0]=bits[0].cut(slot)
  bits += [beam,upright,hook]
  for sg in [-1,1]:
   stop=box(33,37.7,27.25,28.8,-2.2,3)
   if sign<0:stop=stop.mirror(V(),V(1,0,0))
   if sg<0:stop=stop.mirror(V(),V(0,1,0))
   bits.append(stop)
 out=bits[0].multiFuse(bits[1:]).removeSplitter()
 assert out.isValid() and len(out.Solids)==1,('cradle',len(out.Solids))
 return out

def transforms():
 # Board centre, backing face normal; use actual neutral BREP unchanged.
 r=A.Rotation(V(1,0,0),90)*A.Rotation(V(0,0,1),90)
 return [A.Placement(V(0,0,58),A.Rotation()),A.Placement(V(0,-63,0),r)]

def apply(d):
 if d.getObject('CncShieldDelta'):
  assert d.CncShieldDelta.Label==SPEC,'Different shield delta already present'
  return {'already_applied':True}
 print("Snapshotting preservation state",flush=True)
 before=snapshot(d)
 frame=d.PendulumFrame;fp=frame.Placement
 assert len(frame.Shape.Solids)==1
 original=frame.Shape.copy();original.Placement=A.Placement()
 rotations=transforms();cutters=[];mounts=[];shields=[]
 for i,tr in enumerate(rotations,1):
  o=d.getObject('GCncShield'+str(i));assert d.Pendulum in o.InList,'Shields must remain Pendulum children'
  raw=o.Shape.copy();raw.Placement=A.Placement()
  b=raw.BoundBox
  assert all(abs(a-b)<1e-5 for a,b in zip([b.XLength,b.YLength,b.ZLength],[69,54,9.8]))
  # Normalize the existing envelope's centre in-plane and backing Z only via Placement.
  origin=V((b.XMin+b.XMax)/2,(b.YMin+b.YMax)/2,b.ZMin)
  o.Placement=tr*A.Placement(-origin,A.Rotation())
  shields.append(world(o))
  cut=box(-34.8,34.8,-27.3,27.3,0,26 if i==1 else 19.8)
  cut.Placement=tr;cutters.append(cut)
  c=cradle();c.Placement=tr;mounts.append(c)
 # Delta in Pendulum-local coordinates; no arm, elbow, or other source changes.
 print("Building local frame delta",flush=True)
 cut=Part.makeCompound(cutters)
 # Preserve the existing rear frame tongue: a local U brace passes below the board and behind its 10mm access region.
 brace=box(15.5,18.5,-84.8,-61,-36,-34.8).fuse(box(15.5,18.5,-84.8,-82.8,-36,1))
 mounts.append(brace)
 out=original.cut(cut).multiFuse(mounts).removeSplitter()
 assert out.isValid() and len(out.Solids)==1,('frame must remain a connected solid',len(out.Solids))
 out.Placement=fp;frame.Shape=out
 meta=d.addObject('App::FeaturePython','CncShieldDelta');meta.Label=SPEC
 meta.addProperty('App::PropertyString','Specification');meta.Specification=SPEC
 meta.addProperty('App::PropertyString','PrintOrientation');meta.PrintOrientation='Integrated local cradles: each backing plane down; in-plane spring tongues, 45 degree supported hooks. Whole frame orientation not certified.'
 # Object-only recompute: do not reevaluate any unrelated expressions.
 frame.recompute();meta.recompute()
 allowed={('GCncShield1','Placement'),('GCncShield2','Placement'),('PendulumFrame','Shape')}
 print("Checking preservation",flush=True)
 errors=compare(d,before,allowed);assert not errors,errors
 # Precise spatial preservation proof: changed material is inside the explicit cuts/additions.
 print("Proving spatial delta bounds",flush=True)
 removed=original.cut(out);added=out.cut(original)
 domain=Part.makeCompound(cutters+mounts)
 outside_removed=removed.cut(domain).Volume;outside_added=added.cut(domain).Volume
 assert abs(outside_removed)<1e-5 and abs(outside_added)<1e-5
 report={'already_applied':False,'spec':SPEC,'unrelated_properties_and_brep_preserved':True,'preexisting_objects_checked':len(before),'allowed_changes':[list(x) for x in sorted(allowed)],'frame_added_mm3':added.Volume,'frame_removed_mm3':removed.Volume,'frame_delta_outside_explicit_domains_mm3':[outside_removed,outside_added],'frame_solids':len(out.Solids),'frame_valid':out.isValid(),'shield_sizes_mm':[[69,54,9.8]]*2,'component_clearance_reservation_mm':[12,10],'release_travel_mm':1.6,'hook_overlap_mm':.6,'hook_vertical_gap_mm':1.1,'cantilever_mm':[20,1.2,2.2]}
 for i,t in enumerate(cutters):t.exportBrep(str(ROOT/f'cut-domain-{i+1}.brep'))
 for i,t in enumerate(mounts):t.exportBrep(str(ROOT/f'mount-domain-{i+1}.brep'))
 return report

if __name__=='__main__':
 src=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT.parent/'spatial-elbow-cord/Ball_v8_spatial_elbows.FCStd'
 dest=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else ROOT/'Ball_v8_cnc_shields_candidate.FCStd'
 assert src!=dest and dest.parent==ROOT,'Output must be a separately named file inside shield directory'
 d=A.openDocument(str(src));report=apply(d);d.saveAs(str(dest));A.closeDocument(d.Name)
 report.update(input=str(src),input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),output=str(dest),output_sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
 (ROOT/'application.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
