"""Independent wire/loading gates for the exact integral V8 candidate."""
import runpy
from pathlib import Path
import FreeCAD as A
R=Path(__file__).resolve().parent
for name in('_v8_integral_loading.py','_v8_integral_loading_sweep.py','_v8_integral_wiring.py','_v8_integral_winders.py'):
 for doc in list(A.listDocuments().values()):A.closeDocument(doc.Name)
 print('INTEGRAL_AUX_START',name,flush=True)
 runpy.run_path(str(R/name),run_name='__main__')
 print('INTEGRAL_AUX_DONE',name,flush=True)
