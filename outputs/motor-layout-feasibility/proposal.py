exec((__import__('pathlib').Path(__file__).parent/'probe.py').read_text().split("r={n:")[0])
import math
sys.path.insert(0,str(ROOT.parents[1]/'CAD/tools'))
from parallel_collision import check_pairs
V=A.Vector
S={n:world(d.getObject(n)) for n in names if d.getObject(n)}
for side in 'RL':
 for i,s in enumerate(S.pop('GElbow'+side).Solids):S[f'GElbow{side}.{i}']=s
source=S['GElbowR.5'].fuse(Part.makeBox(34,42,42,V(26,-48,0))).removeSplitter()
p=A.Placement(V(-11,48.5,24.5),A.Rotation());m=source.copy();m.Placement=p*m.Placement
S['proposed-motor']=m
# Equal radius open round-belt route in preserved original inboard plane.
x=62.3;cy=21.5;cz=45.5;r=5.05;C=math.hypot(cy,cz);ny=-cz/C;nz=cy/C
ends=[]
for sign in [-1,1]:
 a=V(x,sign*r*ny,sign*r*nz);b=V(x,cy+sign*r*ny,cz+sign*r*nz)
 ends.append(Part.makeCylinder(.5,(b-a).Length,a,b-a))
# full 1mm belt loops (conservative full tori rather than only contact arcs)
S['belt']=Part.makeCompound(ends+[Part.makeTorus(r,.5,V(x,0,0),V(1,0,0)),Part.makeTorus(r,.5,V(x,cy,cz),V(1,0,0))])
def cyl(rad,start,end):return Part.makeCylinder(rad,end-start,V(start,cy,cz),V(1,0,0))
# Custom hollow sleeve couples saved 4.4mm shaft to 4mm supported extension. No imaginary long motor shaft.
S['coupler']=cyl(3.5,50.7,54.5).cut(cyl(2.2,50.6,53)).cut(cyl(2,52.9,54.6))
S['extension']=cyl(2,53,64)
S['bearing1']=cyl(4,54.7,57.7).cut(cyl(2,54.6,57.8))
S['bearing2']=cyl(4,58,61).cut(cyl(2,57.9,61.1))
# Existing pulley translated to new shaft axis; same groove and belt plane, 1:1 unchanged.
S['pulley']=cyl(4.55,61.6,63).fuse(cyl(6.15,61.1,61.6)).fuse(cyl(6.15,63,63.5)).cut(cyl(2,61,63.6))
# Entire conservative stock motor envelope translated 120mm +X. Includes shaft/boss; wires unknown.
b=m.BoundBox;S['removal-envelope']=Part.makeBox(b.XLength+120,b.YLength,b.ZLength,V(b.XMin,b.YMin,b.ZMin))
# Proposed complete pocket + access corridor as explicit EDIT DOMAIN ONLY, not a qualified frame.
S['mount-edit-domain']=Part.makeBox(b.XLength+2,b.YLength+8,b.ZLength+8,V(b.XMin-1,b.YMin-4,b.ZMin-4))
neighbor=[n for n in S if n not in ['GElbowR.5','GElbowR.6','GElbowR.7','GElbowR.8'] and n not in ['proposed-motor','belt','coupler','extension','bearing1','bearing2','pulley','removal-envelope','mount-edit-domain']]
pairs=[(k,n) for k in ['proposed-motor','belt','coupler','extension','bearing1','bearing2','pulley','removal-envelope','mount-edit-domain'] for n in neighbor]
R=check_pairs(S,pairs,workers=8,pair_timeout=120)
rows=[dict(pair=q,volume_mm3=v.volume,bounds=v.bounds) for q,v in zip(pairs,R) if v.volume>1e-5]
# Gap measurements are exact surface distances; nonzero values are NOT used to override intersections.
gaps={n:m.distToShape(S[n])[0] for n in ['ShellRightJ','ShellLeftJ','MainMotor','MainGear','GElbowR.0','GArmLidR','GCncShield2','BatteryCase','GCoins']}
for k in ['proposed-motor','belt','coupler','extension','bearing1','bearing2','pulley','removal-envelope','mount-edit-domain']:S[k].exportBrep(str(ROOT/(k+'.brep')))
report=dict(status='BLOCKED_CONDITIONAL_LAYOUT_NOT_FEASIBLE_AS_INSTALLED',source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),pose_matrix=list(p.toMatrix().A),body_center=[32,21.5,45.5],shaft_axis=[1,0,0],motor_bounds=bounds(m),body_dimensions=[34,42,42],translation_norm=V(-11,48.5,24.5).Length,belt=dict(plane_x=62.3,centers_yz=[[0,0],[cy,cz]],pitch_radius=r,diameter=1,center_distance=C,nominal_pitch_length=2*C+2*math.pi*r,ratio=1,groove_bottom_radius=4.55,flange_radius=6.15),bearings=dict(type='MR84 dimensional concept, unselected vendor',bore=4,OD=8,width=3,axis_yz=[cy,cz],x_intervals=[[54.7,57.7],[58,61]]),mount_domain_bounds=bounds(S['mount-edit-domain']),collisions=rows,motor_gaps_mm=gaps,service=dict(direction=[1,0,0],distance=120,conservative_envelope=bounds(S['removal-envelope']),passed=False,unknowns=['stock connector/lead geometry','clip release and tool/finger access','supported bracket and clip topology','belt tension/traction/load','continuous operating sweep']),passed=False)
(ROOT/'proposal.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
