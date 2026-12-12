"""Whole proposed caps, actual material release, V2 shells and stock service."""
import os,sys,json,hashlib,ast,math,itertools
from pathlib import Path
import FreeCAD as A,Part
import ballgen7_practical as b
R=Path(__file__).parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_practical_v7/candidate/Ball_v7.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);physical=set()
for node in ast.parse((R/'_v7_practical.py').read_text()).body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE')for t in node.targets):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);q=o.Shape.copy();q.Placement=o.getGlobalPlacement()*o.Placement.inverse()*q.Placement;return q
sh={n:world(n)for n in physical};r={'ready':False,'baseline_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'generator_sha256':b._GENERATOR_REVISION,'actual_release_states':[],'batches':{}}
for side,sx in(('R',1),('L',-1)):
 q=b.fuse([d.getObject(n+side).Shape for n in('CapDiscCut','CapFlare','Axle')]+[b.cap_clip(p,sx)]).cut(d.getObject('CapHoles'+side).Shape)
 assert q.isValid()and len(q.Solids)==1,('cap prototype rootedness',side,q.isValid(),len(q.Solids));sh['Cap'+side]=q;q.exportBrep(str(O/('proposed_cap'+side+'.brep')))
source=ast.parse((R/'_v7_practical_audit.py').read_text())
for node in source.body:
 if isinstance(node,ast.FunctionDef)and node.name=='cap_release':exec(compile(ast.Module(body=[node],type_ignores=[]),str(R/'_v7_practical_audit.py'),'exec'))
def write():(O/'practical_cap_probe.json').write_text(json.dumps(r,indent=2))
def batch(label,pairs,positive=False):
 rr=check_pairs(sh,pairs,workers=2);rows=[dict(a=a,b=bb,volume=v.volume,bounds=v.bounds)for(a,bb),v in zip(pairs,rr)];r['batches'][label]={'complete':len(rr)==len(pairs),'rows':rows,'hits':[q for q in rows if(q['volume']<.001 if positive else q['volume']>.01)]};write();print(label,'hits',r['batches'][label]['hits'],flush=True)
pairs=[]
for side in('R','L'):
 for other in physical-{'Cap'+side}:pairs.append(('Cap'+side,other))
batch('whole_caps_both_saved_shells_all_installed_hardware_and_coils',pairs)
pairs=[]
for side in('R','L'):
 for rel in(0.,.3,.6,.9,1.2):
  key='released'+side+str(rel);sh[key]=cap_release(side,rel)
  # Shell is removed for cap service. Installed shell fit is checked above.
  for other in physical-{'Cap'+side,'ShellRightJ','ShellLeftJ'}:pairs.append((key,other))
batch('actual_material_release_with_all_other_installed_components',pairs)
pairs=[]
for side in('R','L'):
 sx=1 if side=='R'else-1;absent={'Cap'+side,'ShellRightJ','ShellLeftJ','GSideExt'+side,'GArm'+side,'GArmSpacer'+side,'PoleBearing'+side,'GPoleAdapter'+side}
 for dist in(0.,.1,.2,.4,.6,.8,1.,1.4,2.,3.,5.,8.,12.,20.,35.,60.):
  key='withdraw'+side+str(dist);sh[key]=sh['released'+side+'1.2'].copy();sh[key].translate(V(sx*dist,0,0))
  for other in physical-absent:pairs.append((key,other))
batch('actual_released_cap_withdrawal_service_order',pairs)
pairs=[]
for side in('R','L'):
 for sign in(-1,1):
  key='capture'+side+str(sign);sh[key]=sh['Cap'+side].copy();sh[key].translate(V(sign*(1 if side=='R'else-1)*.65,0,0));pairs.append((key,'PendulumFrame'))
batch('positive_axial_capture',pairs,True)
r['ready']=all(q['complete']and not q['hits']for q in r['batches'].values());write();print('CAP_PROBE_READY',r['ready'],flush=True)
