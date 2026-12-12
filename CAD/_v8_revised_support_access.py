"""Recheck the fifteen manufacturing access corridors on the revised native frame."""
import os,sys,json,hashlib
from pathlib import Path
import FreeCAD as App,Part
import ballgen8_functional,ballgen8_screwfree
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'))
from parallel_collision import check_pairs
src=R/'screwfree_v8/stepdown_revised_candidate/Ball_v8.FCStd'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='b3f0fba3e83726d51b83086822b3744c9eb7bf320f942fff9606d1c9b60939c7'
d=App.openDocument(str(src));r=json.loads((R/'screwfree_v8/support_review.json').read_text());sh={'frame':d.PendulumFrame.Shape.copy()};pairs=[]
for row in r['frame_island_removal_routes']:
 key=str(row['island_index']);sh[key]=Part.makeCylinder(row['tool_diameter_mm']/2,row['cleanup_length_mm'],App.Vector(*row['cleanup_pick_origin_mm']),App.Vector(*row['cleanup_direction']));pairs.append((key,'frame'))
results=check_pairs(sh,pairs,workers=3);report={'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'rows':[{'island_index':int(pair[0]),'frame_common_mm3':x.volume}for pair,x in zip(pairs,results)],'ready':len(results)==15 and all(x.volume<.001 for x in results)}
(O/'revised_support_access.json').write_text(json.dumps(report,indent=2));assert report['ready'];print('ALL15REVISED_SUPPORT_ROUTES_CLEAR',flush=True)
