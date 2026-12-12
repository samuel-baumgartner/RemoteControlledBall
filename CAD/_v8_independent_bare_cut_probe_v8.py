"""Read-only V8 compound-operand cut consistency and strict witness fixture."""
import os,sys,json,hashlib,time,zipfile
from pathlib import Path
import FreeCAD as App,Part
R=Path(__file__).parent;sys.path[:0]=[str(R/'generator'),str(R/'tools')]
import ballgen8_functional,ballgen8_screwfree as bg
from parallel_collision import check_pairs
O=Path(os.environ['REMOTE_OUTPUT_DIR']);d=App.openDocument(str(R/'screwfree_v8/checkpoint/Ball_v8_screwfree_checkpoint.FCStd'));p=bg.P(d.Params)
def world(o):
 s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
def roundtrip(s):
 out=Part.Shape();out.importBrepFromString(s.exportBrepToString());return out
base=world(d.PendulumTrimmed);print('BASE',base.ShapeType,len(base.Solids),base.Volume,base.Placement,flush=True)
r={'source':hashlib.sha256((R/'generator/ballgen8_screwfree.py').read_bytes()).hexdigest(),'base':{'type':base.ShapeType,'solids':len(base.Solids),'volume':base.Volume},'variants':[]}
sweep=bg.arm_sweep(p);print('SWEEP',sweep.ShapeType,len(sweep.Solids),sweep.Volume,sweep.Placement,flush=True)
actual=world(d.WSMotor);ss={'base':base,'sweep':sweep,'motor-90':bg.ry(actual,-90),'motor90':bg.ry(actual,90)}
for name,s in ss.items():s.exportBrep(str(O/(name+'.brep')))
variants={'compound cut compound':base.copy().cut(sweep.copy())}
variants['each bare base cut compound']=Part.makeCompound([solid.copy().cut(sweep.copy())for solid in base.Solids])
variants['each roundtripped bare base cut compound']=Part.makeCompound([roundtrip(solid).cut(roundtrip(sweep))for solid in base.Solids])
if len(sweep.Solids)==1:
 variants['compound base cut bare sweep']=base.copy().cut(sweep.Solids[0].copy())
 variants['each bare base cut bare sweep']=Part.makeCompound([solid.copy().cut(sweep.Solids[0].copy())for solid in base.Solids])
for name,s in variants.items():ss[name]=s
pairs=[(name,'motor'+str(angle))for name in variants for angle in[-90,90]]
rows=check_pairs(ss,pairs,workers=2)
for pair,row in zip(pairs,rows):
 item={'pair':pair,'volume_mm3':row.volume,'bounds':row.bounds};r['variants'].append(item);print('BARE_VARIANT',item,flush=True)
points=[]
for sx in[-1,1]:
 for delta in[(0,0,0),(.1,0,0),(-.1,0,0),(0,.1,0),(0,-.1,0),(0,0,.1),(0,0,-.1)]:points.append(App.Vector(sx*40+delta[0],24+delta[1],delta[2]))
r['strict_points']=[]
for q in points:
 item={'point':list(q)}
 for name,s in ss.items():item[name]={'aggregate':s.isInside(q,1e-7,False),'anySolid':any(sol.isInside(q,1e-7,False)for sol in s.Solids)}
 r['strict_points'].append(item)
print('STRICT_POINTS',json.dumps(r['strict_points']),flush=True)
(O/'v8_bare_cut_peer.json').write_text(json.dumps(r,indent=2))
with zipfile.ZipFile(O/'v8_cut_inconsistency_fixture.zip','w',zipfile.ZIP_DEFLATED)as z:
 for file in O.glob('*.brep'):z.write(file,file.name)
 z.write(O/'v8_bare_cut_peer.json','provenance.json')
print('FIXTURE_SAVED',flush=True)
