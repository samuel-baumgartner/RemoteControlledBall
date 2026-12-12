exec((__import__('pathlib').Path(__file__).parent/'probe.py').read_text().split("r={n:")[0])
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
S={n:world(d.getObject(n)) for n in names if d.getObject(n)}
for side in 'RL':
 for i,s in enumerate(S.pop('GElbow'+side).Solids):S[f'GElbow{side}.{i}']=s
motors=['MainMotor','WSMotor','SideMotorR','SideMotorL','GElbowR.0','GElbowR.5','GElbowL.0','GElbowL.5']
pairs=[]
for m in motors:
 for n in S:
  if m==n or (n in motors and motors.index(n)<motors.index(m)):continue
  if (m,n)==('GElbowR.5','MainGear'):continue # conclusive inherited collision, do not re-audit
  pairs.append((m,n))
R=check_pairs(S,pairs,workers=8,pair_timeout=120)
rows=[dict(pair=p,mm3=r.volume,bounds=r.bounds,pid=r.pid,seconds=r.seconds) for p,r in zip(pairs,R)]
extras=[dict(name=o.Name,label=o.Label,type=o.TypeId,bounds=bounds(world(o))) for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.TypeId!='App::Part' and o.Name not in names and o.ViewObject and o.ViewObject.Visibility]
(ROOT/'full-inventory.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),passed=False,scope='All eight motors versus curated physical part list plus compound constituent solids; known R hand/MainGear inherited rather than repeated',pairs=rows,collisions=[r for r in rows if r['mm3']>1e-5],visible_extras=extras),indent=2))
print('COLLISIONS',json.dumps([r for r in rows if r['mm3']>1e-5]),'EXTRAS',json.dumps(extras),flush=True)
