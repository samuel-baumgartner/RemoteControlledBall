from correct_hardware import *
import sys
sys.path.insert(0,str(P.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
D=open_source();names=json.loads((P.parent/'motor-clip-mounts/physical-names.json').read_text())
def digest(o):return hashlib.sha256(o.Shape.exportBrepToString().encode()).hexdigest()
protected={n:digest(D.getObject(n)) for n in names if D.getObject(n) and n not in {'GElbowR','GElbowL'}}
old_shapes={n:D.getObject(n).Shape.copy() for n in protected}
apply_hardware_correction(D)
a={n:D.getObject(n).Shape.copy() for n in ['GElbowR','GElbowL']}
changed=[n for n,h in protected.items() if digest(D.getObject(n))!=h]
S={};pairs=[]
for n in changed:
 S[n+'-old']=old_shapes[n];S[n+'-new']=D.getObject(n).Shape.copy();pairs.append((n+'-old',n+'-new'))
results=check_pairs(S,pairs,workers=1,pair_timeout=120,log=lambda t:print(t,flush=True)) if pairs else []
for n,v in zip(changed,results):
 assert abs(old_shapes[n].Volume-v.volume)<1e-5 and abs(D.getObject(n).Shape.Volume-v.volume)<1e-5,n
apply_hardware_correction(D)
for n,saved in a.items():
 new=D.getObject(n).Shape
 assert saved.cut(new).Volume<1e-6 and new.cut(saved).Volume<1e-6,n
for side in ['R','L']:
 assert len(D.getObject('GElbow'+side).Shape.Solids)==9
 # Both full corrected cores, no collision subtraction.
 for i in [0,5]:assert D.getObject('GElbow'+side).Shape.Solids[i].isValid()
path=P/'scratch/hardware-correction-test.FCStd';D.saveAs(str(path));A.closeDocument(D.Name);D=A.openDocument(str(path))
reopen={n:D.getObject(n).Shape.copy() for n in ['GElbowR','GElbowL']}
# Save/reopen may normalize BREP serialization. Geometric equality is checked by subtraction.
apply_hardware_correction(D)
for n in ['GElbowR','GElbowL']:
 old=reopen[n]
 new=D.getObject(n).Shape
 assert old.cut(new).Volume<1e-6 and new.cut(old).Volume<1e-6
r={'accepted_integrated':False,'hardware_correction_applied_to_populated_document':True,'idempotent_in_memory':True,'save_reopen_geometric_idempotence':True,'preserved_other_physical_parts_before_save':len(protected),'brep_identical_other_parts':len(protected)-len(changed),'recomputed_representation_changes_geometrically_equal':changed,'protected_hashes':protected,'scratch_file':str(path),'output_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'qualification':'Retains colliding old poses and old inboard drives; NEVER INSTALL'}
(P/'correction-test.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k!='protected_hashes'},indent=2))
