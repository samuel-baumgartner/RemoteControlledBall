"""Bare-frame support-removal approach corridors for every sampled island."""
import os,json,sys,hashlib
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);source=R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd';d=App.openDocument(str(source));frame=d.PendulumFrame.Shape.copy()
# Each ray ends before the support contact, so the target printed surface is
# not counted as an obstruction. Boards/motors/shells are not fitted at cleanup.
rows=[
(0,'left holder underside',(-75.5,25,0),(-1,0,0),25),
(1,'left switch head via open outboard top',(-39.8,25.8,35.95),(0,0,1),40),
(2,'stepdown stand small leading corner',(-38,50.8,47.7),(-1,0,0),45),
(3,'CNC leaf anchor exterior',(-37.8,22.9,45.7),(-1,0,0),45),
(4,'CNC upper stand corner',(-35.4,28.6,65.8),(-1,0,0),45),
(5,'main holder roof top approach',(-13.5,3.2,35.6),(0,0,1),40),
(6,'CNC negative-edge small ledge',(-3.8,-31.5,66.1),(0,0,1),15),
(7,'WS stub external head',(-3.2,76,0),(-1,0,0),45),
(8,'XT60 rim via open solder-tail channel',(1.5,-24,-53.6),(0,-1,0),60),
(9,'XT60 registration hook via open housing channel',(1.8,-5,-60),(0,-1,0),75),
(10,'battery lip through open lower mouth',(13.6,8.4,-86),(0,0,-1),20),
(11,'right switch head from empty central bay',(0,25.8,29.4),(1,0,0),26.2),
(12,'PCB bypass underside from empty upper PCB bay',(30.2,19,52.4),(0,0,1),24),
(13,'main winder first head from empty hatch',(48.2,-16,44.15),(-1,0,0),16),
(14,'main winder second head from empty hatch',(48.2,-4,44.15),(-1,0,0),16)]
rows=[row for row in rows if row[0]==1]
shapes={'frame':frame};pairs=[]
for i,name,origin,direction,length in rows:
 key=str(i);shapes[key]=Part.makeCylinder(.65,length,App.Vector(*origin),App.Vector(*direction));pairs.append((key,'frame'))
result=check_pairs(shapes,pairs,workers=3);report={'candidate_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'tool_diameter_mm':1.3,'scope':'bare-frame manufacturing cleanup only; approach stops before each printed support contact; no claim of support-free printing','rows':[]}
for definition,row in zip(rows,result):
 i,name,origin,direction,length=definition;item={'island_index':i,'feature':name,'origin':origin,'direction':direction,'length_mm':length,'frame_common_mm3':row.volume,'bounds':row.bounds};report['rows'].append(item);print('SUPPORT_ACCESS',item,flush=True)
report['ready']=all(row.volume<.001 for row in result);(O/'support_access_correction.json').write_text(json.dumps(report,indent=2));print('SUPPORT_ACCESS_READY',report['ready'],flush=True)
