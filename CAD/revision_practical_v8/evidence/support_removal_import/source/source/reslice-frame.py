import os,pathlib,subprocess,json,time
R=pathlib.Path(__file__).resolve().parents[1];B=R.parent/'slicer-validation-20261105T214840Z'
s=(R/'config/effective-2.8.1.ini').read_text().replace('support_material_closing_radius = 2\n','support_material_closing_radius = 0\n');(R/'config/frame-radius0.ini').write_text(s)
env=dict(os.environ,HOME=str(R/'home'),XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'home/config'),TMPDIR=str(R/'tmp'));env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
rows=[]
for action,ext in [('--export-gcode','gcode'),('--export-3mf','3mf')]:
 cmd=[str(B/'deps/squashfs-root/AppRun'),'--threads','4','--load',str(R/'config/frame-radius0.ini'),'--center','125,105',action,'--output',str(R/'output'/f'PendulumFrame_radius0_DIAGNOSTIC.{ext}'),str(B/'input/meshes/PendulumFrame.stl')]
 with (R/'logs'/f'Frame-radius0-{ext}.log').open('w') as f:p=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(command=cmd,exit=p.returncode));(R/'output/radius0-slice-results.json').write_text(json.dumps(rows,indent=2));print(ext,p.returncode,flush=True)
