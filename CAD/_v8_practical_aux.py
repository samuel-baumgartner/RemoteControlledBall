"""Final wire/connected battery loading on exact practical V8 native."""
import runpy
from pathlib import Path
import FreeCAD as A
R=Path(__file__).resolve().parent
for name in('_v8_practical_loading.py','_v8_practical_loading_sweep.py','_v8_practical_wiring.py'):
 for d in list(A.listDocuments().values()):A.closeDocument(d.Name)
 runpy.run_path(str(R/name),run_name='__main__')
