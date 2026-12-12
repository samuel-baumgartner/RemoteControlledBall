import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_integral as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
D=A.openDocument(str(R/'revision_integral_v7/candidate/Ball_v7.FCStd'));p=b.P(D.Params);a=b.integral_xt_dimensions(p);x=a['x']+6.35;y=a['y'];z=a['tip']+1.3;sh={'frame':D.PendulumFrame.Shape.copy(),'riser':Part.makeCylinder(.65,z+100,A.Vector(x-.85,y,-100),A.Vector(0,0,1)),'pick':Part.makeCylinder(.65,.65,A.Vector(x-.85,y,z),A.Vector(1,0,0))};pairs=[('riser','frame'),('pick','frame')];rr=check_pairs(sh,pairs,workers=1);rows=[{'a':n,'volume':v.volume}for(n,_),v in zip(pairs,rr)];r={'ready':all(x['volume']<=.001 for x in rows),'candidate_sha256':hashlib.sha256((R/'revision_integral_v7/candidate/Ball_v7.FCStd').read_bytes()).hexdigest(),'route':'1.3mm tool from below−Z atX13.65,Y−7.55 toZ−53.4 thenshort+X ends0.2mm before new hook underside; allhardware absent','rows':rows};(O/'integral_tip_support.json').write_text(json.dumps(r,indent=2));print(r)
