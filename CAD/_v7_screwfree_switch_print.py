import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,MeshPart
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from v7_switch_keeper_geometry import functions
cuts,keeper,local=functions(bg);src=R/'validation_v7_screwfree/checkpoint_v4/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params);out=O/'print_checks';out.mkdir();rows=[]
for side,sign in (('A',1),('B',-1)):
 s=keeper(p,sign);s.Placement=App.Placement(App.Vector(),App.Rotation(App.Vector(1,0,0),-90)).multiply(s.Placement);mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.05,AngularDeflection=.15,Relative=False);mesh.translate(0.,0.,-mesh.BoundBox.ZMin);file='GSwitchKeeper'+side+'.stl';mesh.write(str(out/file));rows.append({'name':'GSwitchKeeper'+side,'file':file,'orientation':'front stop plate down, -Y up','bed_z':mesh.BoundBox.ZMin,'valid':s.isValid(),'solids':len(s.Solids),'supports_required':True,'support_notes':'Topleaf axial barb projects0.4mm sideways from existing finger core. A calibrated shortbridge or tiny accessible local support may be needed under that exposed ridge; remove with cap loose. SideTtoes and fingers start in the flat plate; no closed support cavity.'})
(out/'manifest.json').write_text(json.dumps(rows,indent=2));(O/'switch_print_report.json').write_text(json.dumps({'ready':all(q['valid']and q['solids']==1 and abs(q['bed_z'])<1e-6 for q in rows),'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((R/'tools/v7_switch_keeper_geometry.py').read_bytes()).hexdigest(),'parts':rows},indent=2));print('EXPORTED SWITCH KEEPERS',flush=True)
