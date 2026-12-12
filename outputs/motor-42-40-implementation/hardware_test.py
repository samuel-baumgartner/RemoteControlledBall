from geometry import *
import platform,sys
D=open_source();M=motors(D);s=M['HandR'];contract=json.loads((P/'hardware-contract.json').read_text())
core=Part.makeBox(40,42,42,V(-20,-21,-21));assert core.cut(s).Volume<1e-6
assert s.isValid() and len(s.Solids)==1
hub=Part.makeCylinder(2.5,12,V(24,0,0),V(1,0,0));assert hub.cut(s).Volume<1e-6
# Three-dimensional section of whole full stock core, no old Boolean shaving.
assert abs(core.Volume-70560)<1e-6
r={'corrected_shape_valid':True,'core_volume_mm3':core.Volume,'core_missing_mm3':core.cut(s).Volume,'hub_land_mm':12,'hub_missing_mm3':hub.cut(s).Volume,'hardware_unknowns':contract['boss_design_reserve'],'originals_exact':{},'python':sys.executable,'host':platform.node(),'FreeCAD':A.Version(),'OCCT':Part.OCC_VERSION,'accepted_integrated':False}
for n in ['WSMotor','SideMotorR','SideMotorL']:
 # normalization and its inverse preserve complete volume/stock shape.
 r['originals_exact'][n]={'source_volume':world(D.getObject(n)).Volume,'normalized_volume':M[n].Volume,'volume_equal':abs(world(D.getObject(n)).Volume-M[n].Volume)<1e-6}
assert all(v['volume_equal'] for v in r['originals_exact'].values())
(P/'hardware-test.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
