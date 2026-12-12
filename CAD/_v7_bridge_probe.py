"""Measure actual gaps between retained frame and detached functional features."""
import json,os,zipfile
from pathlib import Path
import Part
out=Path(os.environ['REMOTE_OUTPUT_DIR']);root=Path(__file__).resolve().parent
with zipfile.ZipFile(root/'_v7_geometry_diagnostic.FCStd') as z:
 def load(name):
  path=out/(name+'.brep');path.write_bytes(z.read(name+'.Shape.brp'));shape=Part.Shape();shape.importBrep(str(path));return shape
 frame=load('PendulumFrameRaw');parts=sorted(frame.Solids,key=lambda s:s.Volume,reverse=True);base=parts[0]
 report=[]
 for piece in parts[1:]:
  if piece.Volume<.1:continue
  distance,points,info=piece.distToShape(base)
  entry={'volume':piece.Volume,'distance':distance,'closest_points':[{'piece':[a.x,a.y,a.z],'frame':[b.x,b.y,b.z]} for a,b in points[:5]]}
  report.append(entry)
(out/'v7_bridge_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
