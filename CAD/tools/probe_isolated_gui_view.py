"""Read private isolated GUI state; no document mutation or save."""
import json, os
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui
try:
 from PySide6 import QtWidgets
except ImportError:
 from PySide2 import QtWidgets
R=Path(__file__).resolve().parents[1];O=Path(os.environ['REMOTE_OUTPUT_DIR'])
Gui.getMainWindow().show()
d=App.openDocument(str(R/'Ball_v8.FCStd'));App.setActiveDocument(d.Name)
Gui.updateGui();mw=Gui.getMainWindow()
report={'before':[],'after':[]}
for mdi in mw.findChildren(QtWidgets.QMdiArea):
 for w in mdi.subWindowList():
  report['before'].append({'title':w.windowTitle(),'object':w.objectName(),'class':w.metaObject().className(),'widget_class':w.widget().metaObject().className()})
  if d.Label in w.windowTitle():mdi.setActiveSubWindow(w)
Gui.updateGui()
for mdi in mw.findChildren(QtWidgets.QMdiArea):
 report['after'].append({'active':mdi.activeSubWindow().windowTitle() if mdi.activeSubWindow() else None})
Gui.activeDocument().activeView().saveImage(str(O/'v8_view.png'),1600,1200,'White')
mw.grab().save(str(O/'v8_window.png'))
(O/'gui_view_probe.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
