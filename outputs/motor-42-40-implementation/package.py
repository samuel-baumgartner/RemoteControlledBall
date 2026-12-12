"""Package an explicitly unaccepted handoff; never generates canonical-named CAD."""
from pathlib import Path
import hashlib,json,zipfile,platform,sys
P=Path(__file__).resolve().parent
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=P.parent/'spatial-elbow-cord-compact/Ball_v8_spatial_elbows_compact.FCStd'
assert H(source)=='2d39c5d4a7ec0ee0fbddddf4849fc179cb0e7ca3df71bfc577bf0df94f7e485b'
assert not (P/'Ball_v8_spatial_elbows_connected.FCStd').exists()
required=['eight_motor_pairs','drives','rooted_mounts','release','assembly','operating_motion','save_reopen','idempotence','external_geometry','shield_mounts','print_support_cleanup']
r={'accepted':False,'completed_task':False,'source_sha256':H(source),'host':platform.node(),'environmentId':'5ba7006e-b7f9-4496-aa9e-09376052e9df','no_source_or_canonical_install':True,'stages':{n:'NOT PASSED / NO INTEGRATED ASSEMBLY' for n in required},'hardware_correction':json.loads((P/'hardware-test.json').read_text()),'populated_document_correction':json.loads((P/'correction-test.json').read_text()),'static_inventory':{'file':'static-pair-inventory.json','pairs':json.loads((P/'static-pair-inventory.json').read_text())['pair_count'],'passed':False},'source_image_sha256':H(P.parent/'motor-repack-implementation/selected-motor-dimensions.png'),'source_metadata_sha256':H(P.parent/'motor-repack-implementation/selected-motor.json'),'dependencies':{str(f):H(f) for f in [P.parents[1]/'CAD/tools/parallel_collision.py',P.parents[1]/'reports/v9-resume/deps/squashfs-root/usr/bin/python']}}
(P/'validation.json').write_text(json.dumps(r,indent=2))
files=[p for p in sorted(P.rglob('*')) if p.is_file() and p.suffix not in {'.zip','.pyc'} and p.name!='manifest.json' and p.suffix!='.FCStd1']
(P/'manifest.json').write_text(json.dumps({str(p.relative_to(P)):{'sha256':H(p),'bytes':p.stat().st_size} for p in files},indent=2))
with zipfile.ZipFile(P/'engineering-handoff.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in files+[P/'manifest.json']:z.write(f,str(f.relative_to(P)))
print(json.dumps({'accepted':False,'zip':str(P/'engineering-handoff.zip'),'zip_sha256':H(P/'engineering-handoff.zip'),'file_count':len(files)+1,'source_sha256':H(source)},indent=2))
