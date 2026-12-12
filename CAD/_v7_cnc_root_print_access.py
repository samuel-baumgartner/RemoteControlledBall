"""External support cleanup below the CNC root's flagged first layer."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen7_screwfree as bg
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
src=R/'validation_v7_screwfree/checkpoint_v5/Ball_v7.FCStd';d=App.openDocument(str(src));p=bg.P(d.Params);b=bg.board(p,'cnc');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b)
# First-root support can be reached on its exposed -X underside, beyond the
# original PCB plate's leftface, rather than through the narrowroot joint.
s=bg.placed(Part.makeCylinder(.65,18.,App.Vector(u0-3.5,v1-6.,n0-15.1),App.Vector(0,1,0)),b['th']);rr=check_pairs({'pick':s,'frame':d.PendulumFrame.Shape},[('pick','frame')],workers=1);r={'ready':rr[0].volume<.001,'model_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'diameter_mm':1.3,'volume':rr[0].volume,'bounds':rr[0].bounds,'scope':'Exposed CNCarch/catch-root support below firstx-upface; keepboards/cradleoff. Beam-face supports separately use the two1.6mm gaps/openZcorridors.'};(O/'cnc_root_print_access.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
