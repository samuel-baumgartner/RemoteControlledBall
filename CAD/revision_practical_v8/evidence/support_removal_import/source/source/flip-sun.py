from pathlib import Path
import trimesh,numpy as np,json,hashlib,subprocess,os
R=Path(__file__).resolve().parents[1];B=R.parent/'slicer-validation-20261105T214840Z';src=B/'input/meshes/GArmPlateR.stl';m=trimesh.load_mesh(src);before=dict(bounds=m.bounds.tolist(),volume=float(m.volume),watertight=bool(m.is_watertight),faces=len(m.faces));T=np.diag([1.,-1.,-1.,1.]);m.apply_transform(T);shift=-m.bounds[0];m.apply_translation(shift);T[:3,3]=shift;dest=R/'input/meshes/GArmPlateRFlipped.stl';m.export(dest)
(R/'output/sun-flip-provenance.json').write_text(json.dumps(dict(source=str(src),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),derivative=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),transform=T.tolist(),before=before,after=dict(bounds=m.bounds.tolist(),volume=float(m.volume),watertight=bool(m.is_watertight),faces=len(m.faces)),print_implications='180deg X reverses Z normal but preserves layer-plane orientation and nominal anisotropy axes. Opposite face becomes bed. Bed contact/stability and actual generated unsupported bridges must be assessed in this slice.'),indent=2))
env=dict(os.environ,HOME=str(R/'home'),XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'home/config'),TMPDIR=str(R/'tmp'));env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
rows=[]
for action,ext in [('--export-gcode','gcode'),('--export-3mf','3mf')]:
 cmd=[str(B/'deps/squashfs-root/AppRun'),'--threads','4','--load',str(R/'config/effective-2.8.1.ini'),'--center','125,105',action,'--output',str(R/'output'/f'GArmPlateRFlipped_baseline_DIAGNOSTIC.{ext}'),str(dest)]
 with (R/'logs'/f'sun-flipped-{ext}.log').open('w') as f:p=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(command=cmd,exit=p.returncode))
(R/'output/sun-flip-slices.json').write_text(json.dumps(rows,indent=2))
s=(R/'source/analyze-radius0.py').read_text().replace("mesh=trimesh.load_mesh(R.parent/'slicer-validation-20261105T214840Z/input/meshes'/f'{name}.stl')", "mesh=trimesh.load_mesh(R/'input/meshes'/f'{name}.stl')");(R/'source/analyze-flip.py').write_text(s)
