"""Sequentialcaller-threadauditdriver; each collisionworker stillfreshFreeCAD."""
import runpy
from pathlib import Path
import FreeCAD as A
root=Path(__file__).parent
for name in('_v7_layout_core_paths.py','_v7_layout_remaining_mounts.py','_v7_layout_support_tools.py'):
 before=set(A.listDocuments())
 runpy.run_path(str(root/name),run_name='__main__')
 for doc in set(A.listDocuments())-before:A.closeDocument(doc)
