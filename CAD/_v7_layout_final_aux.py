"""Final sequential caller-thread proofs; independent collisions use two workers."""
import runpy
from pathlib import Path
import FreeCAD as A
root=Path(__file__).parent
for name in('_v7_layout_core_paths.py','_v7_layout_remaining_mounts.py','_v7_layout_small_mounts.py','_v7_layout_support_tools.py','_v7_layout_wire_probe.py','_v7_layout_ws_assembly.py'):
 before=set(A.listDocuments());runpy.run_path(str(root/name),run_name='__main__')
 for doc in set(A.listDocuments())-before:A.closeDocument(doc)
