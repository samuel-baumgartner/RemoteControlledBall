from build import *
D=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));k=json.loads((ROOT/'kinematics.json').read_text());out=ROOT/'metal';out.mkdir(exist_ok=True);manifest=[]
items=[('guide_axle_D3','Cord_axis_m_pin_R',H-26*S+5*U,X,16,'Steel; D3 smooth bearing shoulder, D5x1 head, D1.9x0.54 DIN6799 groove; see README dimensions.'),('root_pin_D6','Compact_pin1_R',H,S,2,'Custom steel; original geometry; M3 axial tap. HeadD9x1.4; overall33.'),('distal_pin_D6','Compact_pin2_R',J,X,2,'Custom steel; overall22, headD9x1.3; D1.6 cross hole at19.5 from underhead.'),('source_steel_shaft_D3','Cord_root_steel_shaft_R',V(119.6,0,0),X,2,'Steel D3x16; two modeled clamp flats0.3deep at1.9 and14.9 from inner end.'),('guide_inner_ring_spacer','Cord_axis_m_inner_spacer_plus_R',H-26*S+5*U,X,32,'Brass/steel; D4/D3.1x1.05; only bearing inner ring contact; measure/shim.'),('root_pin_spacer','Cord_root_pin_spacer_R',H,S,2,'Metal; D8/D6.2x2.9; measure/shim root fork clearance.'),('cord_shoe','Cord_fold_p_shoe_R',J,X,16,'Smooth metal button D1.6x0.5; deburr/polish edges. Drawing remains in neutral drum coordinates.')]
for label,n,c,axis,qty,note in items:
 if label=='cord_shoe':
  aa=next(a for a in k['anchors'] if a['name']=='fold_p');axis=V(*aa['radial']);c=V(*aa['center'])+(aa['radius']+.49)*axis
 z=neutral(D.getObject(n));rot=A.Rotation(axis,V(0,0,1));z.Placement=A.Placement(-rot.multVec(c),rot)
 tmp=A.newDocument('MetalPart');o=tmp.addObject('Part::Feature','Part');o.Shape=z
 path=out/(label+'.step');Part.export([o],str(path));A.closeDocument(tmp.Name)
 manifest.append({'file':str(path.relative_to(ROOT)),'source_object':n,'quantity':qty,'fabrication':note,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(ROOT/'metal-fabrication.json').write_text(json.dumps({'units':'mm','parts':manifest,'standard_hardware':'DIN6799 clips, ISO4762 M2/M3 bolts, set screws, washers and683ZZ bearings per README. STEP parts are metal references, never polymer STL print jobs.'},indent=2))
