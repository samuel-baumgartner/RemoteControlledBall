"""Run the complete release audit on an exact saved geometry checkpoint.

This avoids rebuilding the same expensive geometry a second time. The normal
rebuild-from-backup entry still performs construction and this entire audit.
The checkpoint generator hash must match the loaded code; both construction
and presentation builder hashes are retained in the resulting report.
"""
import hashlib
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
import FreeCAD as App
import FreeCADGui as Gui

root=Path(__file__).parent
builder=(root/'_v8_functional.py').read_text()
# Share the exact physical set, world-coordinate helpers and audit code with
# the canonical builder, rather than maintaining a weaker duplicate checker.
exec(compile(builder[:builder.index('\nimport ballgen8\n')],str(root/'_v8_functional.py'),'exec'))
import ballgen8_functional as bg
checkpoint_meta=json.loads((ROOT/'functional_v8'/'checkpoint_source.json').read_text())
if checkpoint_meta['generator_sha256']!=hashlib.sha256((ROOT/'generator'/'ballgen8_functional.py').read_bytes()).hexdigest():
    raise RuntimeError('Checkpoint generator revision differs from current source')
d=App.openDocument(str(ROOT/'functional_v8'/'checkpoint.FCStd'))
p=d.Params;motion=d.Motion
if any(abs(float(getattr(motion,n)))>1e-8 for n in ('arm_angle_r','arm_angle_l','swing','shell_angle','chassis_angle')):
    raise RuntimeError('Checkpoint must be saved in its verified neutral pose')
shell_parts={'ShellRightJ','ShellLeftJ','PoleBearingR','PoleBearingL','GPoleAdapterR','GPoleAdapterL'}
errors=[(o.Name,str(o.State)) for o in d.Objects if any(k in o.State for k in ('Invalid','Error'))]
if errors:raise RuntimeError(str(errors))
with zipfile.ZipFile(ROOT/'Ball_ringgear_v2.FCStd') as archive:
    xml=ET.fromstring(archive.read('Document.xml'))
props=xml.find('./ObjectData/Object[@name="Params"]/Properties')
bearing_reference={name:float(props.find('./Property[@name="'+name+'"]')[0].attrib['value']) for name in ('bearing_bore','bearing_od','bearing_width','bearing_seat_fit','bearing_shaft_fit','pole_bearing_od','pole_bearing_width','pole_bearing_x')}
a=builder.index('# Prove the stored cutter still covers actual physical parts')
b=builder.index('neutral = snapshot(d)',a)
exec(compile(builder[a:b],str(ROOT/'_v8_functional.py'),'exec'))
tail=builder[builder.index('neutral = snapshot(d)'):]
tail=tail.replace("'bearing_reference':bearing_reference", "'checkpoint_builder_sha256':checkpoint_meta['builder_sha256'],'checkpoint_artifact_sha256':hashlib.sha256((ROOT/'functional_v8'/'checkpoint.FCStd').read_bytes()).hexdigest(),'audit_script_sha256':hashlib.sha256((ROOT/'_v8_validate_checkpoint.py').read_bytes()).hexdigest(),'bearing_reference':bearing_reference")
exec(compile(tail,str(ROOT/'_v8_functional.py'),'exec'))
