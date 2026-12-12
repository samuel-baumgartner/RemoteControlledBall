"""Preflight only: actual normal-frame BREP, never assign any native Shape."""
def run(filename):
 import os,json,hashlib
 from pathlib import Path
 import FreeCAD as A,Part
 R=Path(__file__).resolve().parent
 direct_frame=Part.Shape();fp=R/'revision_practical_v8/final_component_proof/direct_frame.brep';direct_frame.read(str(fp))
 source=(R/filename).read_text().replace("R/'revision_practical_v8/candidate/Ball_v8.FCStd'","R/'revision_practical_v8/final_component_proof/preflight_inputs.FCStd'")
 source=source.replace('def world(n):\n','def world(n):\n if n==\'PendulumFrame\':return direct_frame.copy()\n')
 namespace={'__file__':str(R/filename),'__name__':'__main__','direct_frame':direct_frame}
 try:exec(compile(source,str(R/filename),'exec'),namespace)
 finally:
  if 'r'in namespace:
   namespace['r'].update(preflight_only=True,scope='Actual normally recomputed sequential Frame BREP plus exact saved normal-recomputed other components; no native Shape assignment or native readiness claim.',analysis_frame_brep_sha256=hashlib.sha256(fp.read_bytes()).hexdigest());namespace['write']()
