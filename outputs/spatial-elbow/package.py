from pathlib import Path
import hashlib,json,zipfile
root=Path(__file__).resolve().parent
names=['Ball_v8_spatial_elbows.FCStd','build_spatial.py','verify_spatial.py','verify_persistence.py','finalize_evidence.py','package.py','parallel_collision.py','run.sh','render.sh','render.FCMacro','render_spatial.py','visible.json','kinematics.json','validation.json','persistence.json','renderer.json','overview.png','inward_pose.png','front.png','top.png','README.txt','complete-grid.log','slider-check/verification.json','slider-check/spatial_sliders.png']
with zipfile.ZipFile(root/'deliverables.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for n in names:z.write(root/n,n)
hashes={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in names+['deliverables.zip']}
(root/'SHA256SUMS').write_text(''.join(h+'  '+n+'\n' for n,h in hashes.items()))
print(json.dumps({n:hashes[n] for n in ['Ball_v8_spatial_elbows.FCStd','deliverables.zip']},indent=2))
