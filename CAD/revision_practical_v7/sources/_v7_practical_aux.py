"""Independent complete functional audits of the frozen practical native."""
import os,sys,runpy
from pathlib import Path
R=Path(__file__).parent
for script in('_v7_practical_core.py','_v7_practical_winding.py','_v7_practical_access.py','_v7_practical_support.py','_v7_practical_wire.py','_v7_practical_loading.py'):
 print('START_AUDIT',script,flush=True)
 prior=sys.excepthook
 runpy.run_path(str(R/script),run_name='__main__')
 sys.excepthook=prior
 print('FINISHED_AUDIT',script,flush=True)
