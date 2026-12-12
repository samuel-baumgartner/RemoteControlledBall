"""Actual proposed-cap mass/COM delta against balanced correct-X native."""
import os,json,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);src=R/'revision_practical_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));rows=[];delta=A.Vector()
for side in('R','L'):
 old=d.getObject('Cap'+side).Shape;new=Part.Shape();new.read(str(R/'revision_practical_v7/prototype_geometry'/('proposed_cap'+side+'.brep')))
 def moment(q):return sum((s.CenterOfMass*s.Volume for s in q.Solids),A.Vector())*.734/1e6
 change=moment(new)-moment(old);delta+=change;rows.append({'side':side,'before_volume':old.Volume,'after_volume':new.Volume,'moment_delta_kg_mm':list(change)})
base=d.Params.battery_x.Value;suggested=base-delta.x/.089;r={'complete':True,'baseline_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'cap_density_g_per_cm3':.734,'rows':rows,'sum_moment_delta_kg_mm':list(delta),'balanced_source_battery_x_mm':base,'recommended_initial_battery_x_mm':suggested};(O/'practical_balance_delta.json').write_text(json.dumps(r,indent=2));print(r,flush=True)
