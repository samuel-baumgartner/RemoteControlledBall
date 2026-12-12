"""Actual XT60 gate service: first move the connector and gate together in the open track."""
import os,sys,json,ast,hashlib
from pathlib import Path
import FreeCAD as A,Part
import ballgen8_layout as b
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);sys.path.insert(0,str(R/'tools'));from parallel_collision import check_pairs
V=A.Vector;src=R/'revision_layout_v8/candidate/Ball_v8.FCStd';d=A.openDocument(str(src));p=b.P(d.Params);physical=set()
for node in ast.parse((R/'_v8_layout.py').read_text()).body:
 if isinstance(node,ast.Assign):
  for t in node.targets:
   if isinstance(t,ast.Name)and t.id in('PRINTED','HARDWARE'):physical.update(ast.literal_eval(node.value))
def world(n):
 o=d.getObject(n);s=o.Shape.copy();s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement;return s
external={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL','GArmR','GArmL','GOutputSpacerR','GOutputSpacerL'};blockers=physical-external-{'GXT60Gate','GXT60'};ss={n:world(n)for n in blockers};xt=world('GXT60');gate=world('GXT60Gate');r={'ready':False,'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'release_states':[],'batches':{},'protocol':{'pre_remove':sorted(external),'jaw_tip_release_mm':.3,'first_translate_connector_and_gate_together_mm':[0,-.25,0],'then_gate_translate_mm':[10,0,0],'then_gate_lower_mm':40.,'connector':'remains0.25mm back in its open-minusY track while gate slides; no stationary mating-part shortcut'}}
def write():(O/'xt60_gate_service.json').write_text(json.dumps(r,indent=2))
for amount in(0.,.075,.15,.225,.3):
 q=b.sf_xt60_gate(p,amount);r['release_states'].append({'amount':amount,'valid':q.isValid(),'solids':len(q.Solids),'volume_delta':q.Volume-gate.Volume})
sh=dict(ss);pairs=[]
poses=[(0.,y,0.)for y in(0.,.05,.1,.15,.2,.25)]+[(x,.25,0.)for x in(.1,.3,.5,1.,2.,4.,6.,8.,10.)]+[(10.,.25,z)for z in(.1,.5,1.,2.,4.,8.,16.,24.,40.)]
for i,(x,back,lower)in enumerate(poses):
 q=b.sf_xt60_gate(p,.3);q.translate(V(x,-back,-lower));g='gate'+str(i);sh[g]=q;plug=xt.copy();plug.translate(V(0,-back,0));k='plug'+str(i);sh[k]=plug;pairs.extend((g,n)for n in blockers);pairs.extend((k,n)for n in blockers);pairs.append((g,k))
rr=check_pairs(sh,pairs,workers=2);rows=[{'a':a,'b':bb,'volume':v.volume,'bounds':v.bounds}for(a,bb),v in zip(pairs,rr)];hits=[q for q in rows if q['volume']>.01];r['batches']['coordinated_connector_gate_release']={'passed':not hits,'rows':rows,'hits':hits};r['ready']=not hits and all(q['valid']and q['solids']==1 and abs(q['volume_delta'])<.02 for q in r['release_states']);write();print('XT60_GATE_READY',r['ready'],'hits',len(hits),flush=True)
